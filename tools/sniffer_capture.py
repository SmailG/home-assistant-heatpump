"""Continuous capture of the RS485 sniffer's USB console (receive-only ESPHome build) on the Mac.

Reads the ESP32's serial console with no reset (DTR/RTS held inactive), prefixes each line with the Mac's clock as
[HH:MM:SS.mmm] (the format tools/sniffer_frames.py reads), writes one file per hour to logs/sniffer/stream/YYYYMMDD_HH.log,
gzips each closed hour, and reopens the port after any error (cable pulled, board reset). Never writes to the port.
Run under the ESPHome venv python (pyserial):  caffeinate -i -s <esphome-venv>/bin/python -I tools/sniffer_capture.py PORT [DIR]
"""
import datetime, gzip, os, shutil, sys, time
import serial

PORT = sys.argv[1]
DIR = sys.argv[2] if len(sys.argv) > 2 else "logs/sniffer/stream"
REOPEN_S = 5


def close_hour(path):
    if path and os.path.exists(path):
        with open(path, "rb") as src, gzip.open(path + ".gz", "wb") as dst:
            shutil.copyfileobj(src, dst)
        os.remove(path)


def open_port():
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = PORT, 115200, 1
    s.dtr = False                       # inactive before open: no auto-reset of the ESP32
    s.rts = False
    s.open()
    return s


def main():
    os.makedirs(DIR, exist_ok=True)
    path, out = None, None
    while True:
        try:
            port = open_port()
            buf = b""
            while True:
                buf += port.read(4096)
                *lines, buf = buf.split(b"\n")
                now = datetime.datetime.now()
                want = os.path.join(DIR, now.strftime("%Y%m%d_%H") + ".log")
                if want != path:
                    if out:
                        out.close()
                    close_hour(path)
                    path, out = want, open(want, "a", encoding="utf-8")
                stamp = now.strftime("[%H:%M:%S.%f")[:-3] + "]"
                for raw in lines:
                    out.write(stamp + raw.decode("utf-8", "replace").rstrip("\r") + "\n")
                out.flush()
        except (serial.SerialException, OSError) as e:
            if out:
                out.write(datetime.datetime.now().strftime("[%H:%M:%S.%f")[:-3] + f"] # capture: port error {e!r}, reopening\n")
                out.flush()
            time.sleep(REOPEN_S)


if __name__ == "__main__":
    main()
