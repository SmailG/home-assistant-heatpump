// Passive decoder for the PW060 display's Modbus RTU polls (CC1010B board, slave 1), used by docs/heatpump_rs485_sniffer.yaml.
// It never transmits: it only reassembles the bytes the UART debugger hands over and finds complete, CRC-valid replies.
// Block 0x0000 x 63 (live values) arrives as 01 03 7E <126 data bytes> <CRC lo> <CRC hi> = 131 bytes, about every 2.4 s.
#pragma once
#include <cstddef>
#include <cstdint>
#include <vector>

namespace hp {

constexpr size_t kBlock0Regs = 63;
constexpr size_t kBlock0Len = 3 + 2 * kBlock0Regs + 2;  // address, function, byte count, data, CRC
constexpr size_t kMaxBuffer = 1024;                      // longest reply (0x003F x 310) is 625 bytes
constexpr size_t kKeepTail = kBlock0Len;                 // keep enough to complete a reply split across chunks

inline uint16_t crc16(const uint8_t *b, size_t n) {
  uint16_t c = 0xFFFF;
  for (size_t i = 0; i < n; i++) {
    c ^= b[i];
    for (int k = 0; k < 8; k++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1;
  }
  return c;
}

// Appends nothing; scans buf for a complete block-0x0000 reply. On success fills regs[0..62] (signed, big-endian
// registers), drops everything up to the end of that reply and returns true.
inline bool take_block0(std::vector<uint8_t> &buf, int16_t *regs) {
  for (size_t i = 0; i + kBlock0Len <= buf.size(); i++) {
    if (buf[i] != 0x01 || buf[i + 1] != 0x03 || buf[i + 2] != 2 * kBlock0Regs) continue;
    const uint16_t want = crc16(&buf[i], kBlock0Len - 2);
    const uint16_t got = buf[i + kBlock0Len - 2] | (buf[i + kBlock0Len - 1] << 8);
    if (want != got) continue;
    for (size_t r = 0; r < kBlock0Regs; r++)
      regs[r] = static_cast<int16_t>((buf[i + 3 + 2 * r] << 8) | buf[i + 4 + 2 * r]);
    buf.erase(buf.begin(), buf.begin() + i + kBlock0Len);
    return true;
  }
  if (buf.size() > kMaxBuffer) buf.erase(buf.begin(), buf.end() - kKeepTail);
  return false;
}

inline int bits_set(int16_t w) {
  int n = 0;
  for (uint16_t v = static_cast<uint16_t>(w); v; v &= v - 1) n++;
  return n;
}

// Publish policy (12-11, revised 12-18): the latest value, sent when it differs from the last sent one on a shared
// frame-level publish gate (replaces per-sensor timers whose independent phases skewed Hz vs SH on stops).
// frame_gate opens every min_ms (or immediately on a compressor/defrost transition edge) so all changed sensors
// from one CRC-valid reply publish synchronously.
inline bool frame_gate(bool edge, bool &init, uint32_t &last_ms, uint32_t now, uint32_t min_ms) {
  if (!init || edge || (now - last_ms >= min_ms)) {
    init = true;
    last_ms = now;
    return true;
  }
  return false;
}

inline bool due_gate(float x, float &last, bool gate) {
  if (!gate || x == last) return false;  // NaN != NaN, so the first gated value always passes
  last = x;
  return true;
}

inline bool due(float x, float &last, uint32_t &t, uint32_t now, uint32_t min_ms) {
  if (x == last) return false;
  if (last == last && now - t < min_ms) return false;
  last = x;
  t = now;
  return true;
}

}  // namespace hp
