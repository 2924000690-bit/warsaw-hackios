#!/bin/bash
cd /mnt/d/2/doubao/warsaw/fp_out_win
echo "===== 0x12a00"
python3 adump.py fairplayd_ios_bypass.bundle 0x1000129e0 0x100012b20 2>&1 | head -60
echo "===== 0x768a80"
python3 adump.py fairplayd_ios_bypass.bundle 0x100768a60 0x100768b80 2>&1 | head -60
echo "===== 0x646380"
python3 adump.py fairplayd_ios_bypass.bundle 0x100646380 0x100646420 2>&1 | head -40