#include "heatpump_rs485_decode.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>

static void test_frame_gate() {
  bool init = false;
  uint32_t last_ms = 0;
  float last_hz = NAN, last_sh = NAN;
  // First frame opens gate and publishes both Hz and SH together
  bool g0 = hp::frame_gate(false, init, last_ms, 1000, 10000);
  assert(g0);
  assert(hp::due_gate(31.0f, last_hz, g0) && hp::due_gate(5.0f, last_sh, g0));
  // Within 10 s without edge: gate stays closed even though SH changes
  bool g1 = hp::frame_gate(false, init, last_ms, 5000, 10000);
  assert(!g1 && !hp::due_gate(31.0f, last_hz, g1) && !hp::due_gate(4.5f, last_sh, g1));
  // Compressor stop edge at 7000 ms (< 10 s): gate opens immediately for both Hz and SH
  bool g2 = hp::frame_gate(true, init, last_ms, 7000, 10000);
  assert(g2 && hp::due_gate(0.0f, last_hz, g2) && hp::due_gate(-0.8f, last_sh, g2));
  // Same value on open gate does not republish
  bool g3 = hp::frame_gate(false, init, last_ms, 17500, 10000);
  assert(g3 && !hp::due_gate(0.0f, last_hz, g3) && hp::due_gate(-0.3f, last_sh, g3));
}

int main(int argc, char **argv) {
  test_frame_gate();
  if (argc < 2) {
    printf("frame_gate selftest: all passed\n");
    return 0;
  }
  std::ifstream f(argv[1]); std::string line; std::vector<uint8_t> buf; int n = 0; int16_t r[hp::kBlock0Regs]; int16_t last[hp::kBlock0Regs] = {0};
  while (std::getline(f, line)) {
    auto p = line.find("<<<"); if (p == std::string::npos) continue;
    std::istringstream h(line.substr(p + 3)); std::string tok;
    while (h >> tok) { if (tok.size() >= 2 && isxdigit(tok[0]) && isxdigit(tok[1])) buf.push_back(std::stoi(tok.substr(0, 2), nullptr, 16)); }
    while (hp::take_block0(buf, r)) { n++; std::copy(r, r + hp::kBlock0Regs, last); }
  }
  printf("block0 replies decoded %d; last: inlet %.1f outlet %.1f suction %.1f lpsat %.1f superheat %.1f lp %.2f flow %.2f\n", n,
         last[0x0E]*0.1, last[0x12]*0.1, last[0x15]*0.5, last[0x28]*0.1, last[0x15]*0.5 - last[0x28]*0.1, last[0x2B]*0.01, last[0x30]*0.01);
  return n > 0 ? 0 : 1;
}
