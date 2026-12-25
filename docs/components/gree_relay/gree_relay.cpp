#include "gree_relay.h"

#include <cerrno>
#include <cstring>

#include <lwip/inet.h>

#include "esp_netif.h"
#include "esphome/components/wifi/wifi_component.h"
#include "esphome/core/log.h"
#include "gree_pack.h"

namespace esphome::gree_relay {

static const char *const TAG = "gree_relay";
static constexpr char kScan[] = "{\"t\":\"scan\"}";

static bool sta_ip(uint32_t *ip, uint32_t *mask) {
  if (wifi::global_wifi_component == nullptr || !wifi::global_wifi_component->is_connected())
    return false;
  esp_netif_t *netif = wifi::global_wifi_component->get_esp_netif_sta();
  esp_netif_ip_info_t info{};
  if (netif == nullptr || esp_netif_get_ip_info(netif, &info) != ESP_OK || info.ip.addr == 0)
    return false;
  *ip = info.ip.addr;
  *mask = info.netmask.addr;
  return true;
}

static unsigned oct(uint32_t h, unsigned shift) { return static_cast<unsigned>((h >> shift) & 255u); }

static void log_addr(const char *what, const char *mac, uint32_t addr) {
  const uint32_t h = ntohl(addr);
  if (mac != nullptr && mac[0] != '\0')
    ESP_LOGI(TAG, "%s %s at %u.%u.%u.%u", what, mac, oct(h, 24), oct(h, 16), oct(h, 8), oct(h, 0));
  else
    ESP_LOGI(TAG, "%s %u.%u.%u.%u", what, oct(h, 24), oct(h, 16), oct(h, 8), oct(h, 0));
}

float GreeRelay::get_setup_priority() const { return setup_priority::AFTER_WIFI; }

void GreeRelay::setup() { ESP_LOGI(TAG, "UDP 7000 relay by adapter MAC; the RS485 UART is not used"); }

bool GreeRelay::lan_changed_() const {
  uint32_t ip = 0;
  uint32_t mask = 0;
  if (!sta_ip(&ip, &mask))
    return true;
  return ip != this->self_addr_;
}

void GreeRelay::close_sockets_() {
  this->listen_.reset();
  this->lan_.reset();
  this->sockets_ok_ = false;
  this->phase_ = Phase::kIdle;
}

bool GreeRelay::open_sockets_() {
  uint32_t ip = 0;
  uint32_t mask = 0;
  if (!sta_ip(&ip, &mask))
    return false;
  // Both values are network order. Shift them to host order before the mask math.
  const uint32_t ip_h = ntohl(ip);
  const uint32_t mask_h = ntohl(mask);
  this->self_addr_ = ip;
  this->bcast_addr_ = htonl(ip_h | ~mask_h);

  this->listen_ = socket::socket_udp(AF_INET, IPPROTO_IP);
  this->lan_ = socket::socket_udp(AF_INET, IPPROTO_IP);
  if (this->listen_ == nullptr || this->lan_ == nullptr) {
    ESP_LOGW(TAG, "socket create failed");
    this->close_sockets_();
    return false;
  }
  this->listen_->setblocking(false);
  this->lan_->setblocking(false);
  const int enable = 1;
  this->listen_->setsockopt(SOL_SOCKET, SO_REUSEADDR, &enable, sizeof(enable));
  this->lan_->setsockopt(SOL_SOCKET, SO_BROADCAST, &enable, sizeof(enable));

  struct sockaddr_in any {};
  any.sin_family = AF_INET;
  any.sin_port = htons(kPort);
  any.sin_addr.s_addr = htonl(INADDR_ANY);
  if (this->listen_->bind(reinterpret_cast<struct sockaddr *>(&any), sizeof(any)) != 0) {
    ESP_LOGW(TAG, "bind 7000 failed: errno %d", errno);
    this->close_sockets_();
    return false;
  }

  struct sockaddr_in local {};
  local.sin_family = AF_INET;
  local.sin_port = htons(0);
  local.sin_addr.s_addr = this->self_addr_;
  if (this->lan_->bind(reinterpret_cast<struct sockaddr *>(&local), sizeof(local)) != 0) {
    ESP_LOGW(TAG, "bind lan socket failed: errno %d", errno);
    this->close_sockets_();
    return false;
  }
  this->sockets_ok_ = true;
  log_addr("listening, lan", nullptr, this->self_addr_);
  log_addr("broadcast", nullptr, this->bcast_addr_);
  return true;
}

uint32_t GreeRelay::find_(const char *mac) const {
  for (const auto &slot : this->slots_) {
    if (slot.used && memcmp(slot.mac, mac, 12) == 0)
      return slot.addr;
  }
  return 0;
}

void GreeRelay::remember_(const char *mac, uint32_t addr) {
  Slot *free_slot = nullptr;
  for (auto &slot : this->slots_) {
    if (slot.used && memcmp(slot.mac, mac, 12) == 0) {
      if (slot.addr != addr) {
        slot.addr = addr;
        log_addr("learned", mac, addr);
      }
      return;
    }
    if (!slot.used && free_slot == nullptr)
      free_slot = &slot;
  }
  if (free_slot == nullptr)
    free_slot = &this->slots_[0];
  memcpy(free_slot->mac, mac, 13);
  free_slot->addr = addr;
  free_slot->used = true;
  log_addr("learned", mac, addr);
}

void GreeRelay::forget_(const char *mac) {
  for (auto &slot : this->slots_) {
    if (slot.used && memcmp(slot.mac, mac, 12) == 0)
      slot.used = false;
  }
}

void GreeRelay::send_client_(const uint8_t *data, size_t len) {
  if (!this->have_client_ || this->listen_ == nullptr)
    return;
  this->listen_->sendto(data, len, 0, reinterpret_cast<struct sockaddr *>(&this->client_), this->client_len_);
}

void GreeRelay::send_scan_() {
  struct sockaddr_in to {};
  to.sin_family = AF_INET;
  to.sin_port = htons(kPort);
  to.sin_addr.s_addr = this->bcast_addr_;
  this->lan_->sendto(kScan, sizeof(kScan) - 1, 0, reinterpret_cast<struct sockaddr *>(&to), sizeof(to));
}

void GreeRelay::send_unicast_(uint32_t addr, const uint8_t *data, size_t len) {
  struct sockaddr_in to {};
  to.sin_family = AF_INET;
  to.sin_port = htons(kPort);
  to.sin_addr.s_addr = addr;
  this->lan_->sendto(data, len, 0, reinterpret_cast<struct sockaddr *>(&to), sizeof(to));
}

void GreeRelay::begin_scan_(bool forward_replies) {
  this->forward_replies_ = forward_replies;
  this->send_scan_();
  this->phase_ = Phase::kCollect;
  this->deadline_ = millis() + kCollectMs;
}

void GreeRelay::begin_wait_(uint32_t addr) {
  this->send_unicast_(addr, this->pending_, this->pending_len_);
  this->phase_ = Phase::kWait;
  this->deadline_ = millis() + kReplyMs;
}

void GreeRelay::begin_forward_(const char *mac, const uint8_t *data, size_t len) {
  if (len > kBuf)
    return;
  memcpy(this->pending_, data, len);
  this->pending_len_ = len;
  memcpy(this->pending_mac_, mac, 13);
  this->tried_refresh_ = false;
  const uint32_t addr = this->find_(mac);
  if (addr != 0)
    this->begin_wait_(addr);
  else
    this->begin_scan_(false);
}

void GreeRelay::read_client_() {
  struct sockaddr_storage from {};
  socklen_t from_len = sizeof(from);
  const ssize_t n = this->listen_->recvfrom(this->buf_, kBuf, reinterpret_cast<struct sockaddr *>(&from), &from_len);
  if (n <= 0)
    return;
  uint32_t from_addr = 0;
  if (socket::sockaddr_to_ipv4(reinterpret_cast<struct sockaddr *>(&from), &from_addr) && from_addr == this->self_addr_)
    return;  // our own scan broadcast, delivered back to port 7000
  if (from_addr != inet_addr(this->allowed_client_))
    return;  // the hub forwards between WireGuard peers, so any of them could command the indoors
  this->client_ = from;
  this->client_len_ = from_len;
  this->have_client_ = true;
  const auto req = gree_pack::classify(reinterpret_cast<const char *>(this->buf_), static_cast<size_t>(n));
  if (req.kind == gree_pack::Kind::kScan)
    this->begin_scan_(true);
  else if (req.kind == gree_pack::Kind::kToMac)
    this->begin_forward_(req.mac, this->buf_, static_cast<size_t>(n));
}

void GreeRelay::read_lan_() {
  for (int i = 0; i < 4; i++) {
    struct sockaddr_storage from {};
    socklen_t from_len = sizeof(from);
    const ssize_t n = this->lan_->recvfrom(this->buf_, kBuf, reinterpret_cast<struct sockaddr *>(&from), &from_len);
    if (n <= 0)
      return;
    uint32_t from_addr = 0;
    if (!socket::sockaddr_to_ipv4(reinterpret_cast<struct sockaddr *>(&from), &from_addr) || from_addr == this->self_addr_)
      continue;
    char mac[13];
    if (!gree_pack::reply_mac(reinterpret_cast<const char *>(this->buf_), static_cast<size_t>(n), mac))
      continue;
    this->remember_(mac, from_addr);
    if (this->phase_ == Phase::kCollect && this->forward_replies_)
      this->send_client_(this->buf_, static_cast<size_t>(n));
    else if (this->phase_ == Phase::kWait && memcmp(mac, this->pending_mac_, 12) == 0) {
      this->send_client_(this->buf_, static_cast<size_t>(n));
      this->phase_ = Phase::kIdle;
      return;
    }
  }
}

void GreeRelay::on_timeout_() {
  if (this->phase_ == Phase::kWait && !this->tried_refresh_) {
    this->tried_refresh_ = true;
    log_addr("stale", this->pending_mac_, this->find_(this->pending_mac_));
    this->forget_(this->pending_mac_);
    this->begin_scan_(false);
    return;
  }
  if (this->phase_ == Phase::kCollect && !this->forward_replies_) {
    const uint32_t addr = this->find_(this->pending_mac_);
    if (addr != 0) {
      log_addr("refreshed", this->pending_mac_, addr);
      this->begin_wait_(addr);
      return;
    }
    ESP_LOGW(TAG, "no answer for %s", this->pending_mac_);
  }
  this->phase_ = Phase::kIdle;
}

void GreeRelay::loop() {
  if (!this->sockets_ok_ || (this->phase_ == Phase::kIdle && this->lan_changed_())) {
    if (millis() - this->last_open_attempt_ < 2000)
      return;
    this->last_open_attempt_ = millis();
    this->close_sockets_();
    this->open_sockets_();
    return;
  }
  if (this->phase_ == Phase::kIdle)
    this->read_client_();
  else
    this->read_lan_();
  if (this->phase_ != Phase::kIdle && static_cast<int32_t>(millis() - this->deadline_) >= 0)
    this->on_timeout_();
}

}  // namespace esphome::gree_relay
