#!/bin/bash
#
# https://github.com/P3TERX/Actions-OpenWrt
# File name: diy-part2.sh
# Description: OpenWrt DIY script part 2 (After Update feeds)
#
# Copyright (c) 2019-2024 P3TERX <https://p3terx.com>
#
# This is free software, licensed under the MIT License.
# See /LICENSE for more information.
#

set -euo pipefail
project=$(cd "$(dirname "$0")" && pwd)

python3 "$project/prepare.py"
chmod 755 files/usr/sbin/nexcat-update
printf '%s\n' "${GITHUB_REPOSITORY:-JiuXia2025/photonicat-5gcpe_immwrt}" > files/etc/nexcat-repository
printf '%s\n' "${GITHUB_RUN_NUMBER:-0}" > files/etc/nexcat-build
