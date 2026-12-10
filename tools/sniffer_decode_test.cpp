#include "heatpump_rs485_decode.h"
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
int main(int argc, char **argv) {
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
