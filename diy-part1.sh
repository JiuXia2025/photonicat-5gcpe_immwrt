#!/bin/bash
#
# https://github.com/P3TERX/Actions-OpenWrt
# File name: diy-part1.sh
# Description: OpenWrt DIY script part 1 (Before Update feeds)
#
# Copyright (c) 2019-2024 P3TERX <https://p3terx.com>
#
# This is free software, licensed under the MIT License.
# See /LICENSE for more information.
#

set -euo pipefail

add_feed() {
    local name=$1 source=$2
    sed -i "/^src-git $name /d" feeds.conf.default
    printf 'src-git %s %s\n' "$name" "$source" >> feeds.conf.default
}

add_feed store 'https://github.com/linkease/istore.git^a97ace34f2da358a015b094d326bba2697697f2e'
add_feed qmodem 'https://github.com/FUjr/QModem.git^cf4185da37e4b4c55d91508b359baaccb0ed8a86'

vendor=$(mktemp -d)
trap 'rm -rf "$vendor"' EXIT
mkdir -p package/nexcat

import_packages() {
    local repo=$1 commit=$2 source="$vendor/${1##*/}" path name
    shift 2
    git init -q "$source"
    git -C "$source" fetch -q --depth 1 "https://github.com/$repo.git" "$commit"
    git -C "$source" checkout -q --detach "$commit"
    for path in "$@"; do
        test -f "$source/$path/Makefile"
        name=${path##*/}
        if [[ $name == . ]]; then name=${repo##*/}; fi
        mkdir -p "package/nexcat/$name"
        rsync -a --delete --exclude=.git/ "$source/$path/" "package/nexcat/$name/"
    done
}

import_packages linkease/nas-packages a3f9f1053732101739fcd832f98f8c999f9e7476 \
    network/services/quickstart network/services/quickstart-netpolicy
import_packages linkease/nas-packages-luci 4b5cec731597b60b9644635ca72983655d2aa58f luci/luci-app-quickstart
import_packages eamonxg/luci-theme-aurora 1e0488f3e521e965a18e6ee7735085f01dd07019 .
import_packages eamonxg/luci-app-aurora-config a5299ce0144859f47683ec3bc40805bf616f534f .
