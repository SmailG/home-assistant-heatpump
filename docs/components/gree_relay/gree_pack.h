// Classify a Gree/EWPE UDP datagram without decrypting it.
// The adapter MAC is the outer "cid" on a reply and the outer "tcid" on a request.
// No UART and no sockets: the host test compiles this header on its own.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace gree_pack {

enum class Kind : uint8_t { kIgnore, kScan, kToMac };

struct Request {
  Kind kind;
  char mac[13];
};

inline bool hex_digit_(char c) {
  return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
}

inline char hex_lower_(char c) {
  if (c >= 'A' && c <= 'F')
    return static_cast<char>(c - 'A' + 'a');
  return c;
}

// key is the quoted name, including the quotes, e.g. "\"tcid\"".
inline const char *find_key_(const char *buf, size_t len, const char *key) {
  const size_t klen = strlen(key);
  if (klen == 0 || klen > len)
    return nullptr;
  for (size_t i = 0; i + klen <= len; i++) {
    if (memcmp(buf + i, key, klen) == 0)
      return buf + i + klen;
  }
  return nullptr;
}

inline bool quoted_value_(const char *p, const char *end, const char **out, size_t *out_n) {
  while (p < end && (*p == ' ' || *p == '\t'))
    p++;
  if (p >= end || *p != ':')
    return false;
  p++;
  while (p < end && (*p == ' ' || *p == '\t'))
    p++;
  if (p >= end || *p != '"')
    return false;
  p++;
  const char *start = p;
  while (p < end && *p != '"')
    p++;
  if (p >= end)
    return false;
  *out = start;
  *out_n = static_cast<size_t>(p - start);
  return true;
}

inline bool copy_mac_(const char *s, size_t n, char out[13]) {
  if (n != 12)
    return false;
  for (size_t i = 0; i < 12; i++) {
    if (!hex_digit_(s[i]))
      return false;
    out[i] = hex_lower_(s[i]);
  }
  out[12] = '\0';
  return true;
}

inline Request classify(const char *buf, size_t len) {
  Request req{};
  req.kind = Kind::kIgnore;
  if (buf == nullptr || len == 0)
    return req;
  const char *end = buf + len;
  const char *tkey = find_key_(buf, len, "\"t\"");
  const char *tval = nullptr;
  size_t tn = 0;
  if (tkey != nullptr && quoted_value_(tkey, end, &tval, &tn) && tn == 4 && memcmp(tval, "scan", 4) == 0) {
    req.kind = Kind::kScan;
    return req;
  }
  const char *tcid = find_key_(buf, len, "\"tcid\"");
  const char *mac = nullptr;
  size_t mn = 0;
  if (tcid != nullptr && quoted_value_(tcid, end, &mac, &mn) && copy_mac_(mac, mn, req.mac))
    req.kind = Kind::kToMac;
  return req;
}

// MAC named by a device reply. "app" and anything that is not 12 hex digits is refused.
inline bool reply_mac(const char *buf, size_t len, char out[13]) {
  if (buf == nullptr || len == 0)
    return false;
  const char *cid = find_key_(buf, len, "\"cid\"");
  const char *mac = nullptr;
  size_t mn = 0;
  if (cid == nullptr || !quoted_value_(cid, buf + len, &mac, &mn))
    return false;
  return copy_mac_(mac, mn, out);
}

}  // namespace gree_pack
