#!/usr/bin/env bash
# Installs ffmpeg. A package mirror that hangs or trickles is given up on after a while, and the next
# try asks Ubuntu's main archive instead of the runner's own mirror.
set -u
TRIES=3
UPDATE_SECONDS=90
INSTALL_SECONDS=240

install() {
  sudo timeout "$UPDATE_SECONDS" apt-get update -qq &&
    sudo timeout "$INSTALL_SECONDS" apt-get install -y -qq ffmpeg
}

for try in $(seq "$TRIES"); do
  install && exit 0
  echo "try $try failed; switching to the main archive"
  sudo dpkg --configure -a
  sudo sed -i 's|azure\.archive\.ubuntu\.com|archive.ubuntu.com|g' \
    $(ls /etc/apt/apt-mirrors.txt /etc/apt/sources.list /etc/apt/sources.list.d/*.sources 2>/dev/null)
done
exit 1
