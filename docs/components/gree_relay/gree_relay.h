#pragma once

#include <cstddef>
#include <cstdint>
#include <memory>

#include "esphome/components/socket/socket.h"
#include "esphome/core/component.h"

namespace esphome::gree_relay {

// Forwards Gree/EWPE UDP between whoever can reach this board (the home LAN or
// WireGuard) and the indoor adapters. The map key is the adapter MAC. The IP is
// only the address that MAC last answered from. This component does not touch
// the UART or any GPIO: the RS485 tap stays receive-only.
class GreeRelay : public Component {
 public:
  void setup() override;
  void loop() override;
  float get_setup_priority() const override;
  void set_allowed_client(const char *ip) { this->allowed_client_ = ip; }

 protected:
  static constexpr size_t kSlots = 4;
  static constexpr size_t kBuf = 768;
  static constexpr uint32_t kCollectMs = 1200;
  static constexpr uint32_t kReplyMs = 800;
  static constexpr uint16_t kPort = 7000;

  enum class Phase : uint8_t { kIdle, kCollect, kWait };

  struct Slot {
    char mac[13];
    uint32_t addr;  // IPv4, network order
    bool used;
  };

  bool open_sockets_();
  void close_sockets_();
  void read_client_();
  void read_lan_();
  void on_timeout_();
  void begin_scan_(bool forward_replies);
  void begin_forward_(const char *mac, const uint8_t *data, size_t len);
  void begin_wait_(uint32_t addr);
  void send_scan_();
  void send_unicast_(uint32_t addr, const uint8_t *data, size_t len);
  void send_client_(const uint8_t *data, size_t len);
  uint32_t find_(const char *mac) const;
  void remember_(const char *mac, uint32_t addr);
  void forget_(const char *mac);
  bool lan_changed_() const;

  std::unique_ptr<socket::UDPSocket> listen_;
  std::unique_ptr<socket::UDPSocket> lan_;
  Slot slots_[kSlots]{};
  uint8_t buf_[kBuf]{};
  uint8_t pending_[kBuf]{};
  size_t pending_len_{0};
  char pending_mac_[13]{};
  struct sockaddr_storage client_ {};
  socklen_t client_len_{0};
  bool have_client_{false};
  bool forward_replies_{false};
  bool tried_refresh_{false};
  bool sockets_ok_{false};
  Phase phase_{Phase::kIdle};
  uint32_t deadline_{0};
  uint32_t self_addr_{0};
  const char *allowed_client_{""};
  uint32_t bcast_addr_{0};
  uint32_t last_open_attempt_{0};
};

}  // namespace esphome::gree_relay
