# NexCPE · 光影猫一代 · ImmortalWrt 25.12.2

适用于**第一代光影猫（Ariaboard Photonicat，RK3568）**，不适用于 Photonicat 2（RK3576）。构建前可在现有 OpenWrt 上用 `ubus call system board` 核对型号。ImmortalWrt 的设备标识是 `ariaboard,photonicat`。

## 首次启动

1. 先用网线连接 LAN 口，打开默认网关的管理页面，设置管理员密码。主机名是 `NexCPE`，默认使用 [Aurora](https://github.com/eamonxg/luci-theme-aurora) 主题和 [iStoreOS QuickStart](https://github.com/istoreos/quickstart) 首页。可在首页进入局域网设备管理，在网络菜单配置网口。
2. 每张可用网卡首次检测时生成 `NexCat-5G-xxxxxx` 或 `NexCat-2G-xxxxxx`（末尾是网卡 MAC 后六位）。**每个无线接口独立生成随机 WPA2 密码**，请在 LuCI 的「网络 → 无线 → 编辑 → 无线安全」查看或修改。保留旧配置升级时不会重写已配置的 SSID。
3. 在 **QModem Next** 中确认识别出的 USB 模组、AT 串口、数据接口、SIM 和 APN。按运营商和模组工作模式配置拨号，同一模组不要同时启用其他拨号服务。`mwan3` 已安装，默认不开机启动且预置接口全部关闭；需要时配置接口、网关跃点和策略，再启动并启用服务。

## USB 模组上网模式

固件同时包含以下三种 USB 主机驱动。QModem Next 按模组当前枚举的接口选择拨号方式，不会强制切换模组模式。

| USB 模式 | Linux 驱动 | SRM825 | FM650-CN |
| --- | --- | --- | --- |
| RNDIS | `rndis_host` | 支持 | 支持 |
| CDC-ECM（QModem 显示为 ECM） | `cdc_ether` | 支持 | 支持 |
| MBIM | `cdc_mbim` + `cdc_wdm` | 上游未列出 | 支持 |

表中“支持”指当前 QModem 型号库列出该模式，并非实机测试结果。可用 `lsusb -t` 查看实际绑定的驱动。MBIM 还提供 `umbim` 和 `luci-proto-mbim`，供不使用 QModem 拨号时手动配置，勿同时管理同一控制端口。

## 硬件与服务

| 功能 | 配置 |
| --- | --- |
| 5G | [QModem](https://github.com/FUjr/QModem) 保留上游完整 USB 型号库。美格 **SRM825** 支持配置 ECM、RNDIS、NCM；广和通 **FM650-CN** 另有 MBIM。识别 `FM650CN`、`FM650-CN` 及带厂商前缀的型号回显。包含 QMI、MBIM、NCM、ECM、RNDIS、USB ACM、Option、Qualcomm 等驱动。 |
| 板载无线 | QCA9377 SDIO、ath10k 和配套固件，保留光影猫延迟加载脚本。板载网卡只支持到 802.11ac。 |
| PCIe 无线 | Realtek **RTL8852BE**、8852AE、8852CE；Intel **AX210**、AX200；MediaTek MT7921、MT7922。包含驱动、固件以及 AX210 的 PNVM。 |
| 无线策略 | 每张网卡独立检测，优先 5 GHz、802.11ax HE80，能力不足时按驱动回退。跳过禁用、禁止主动发射及雷达信道，不写死信道号。部分 Intel 卡受固件和监管域限制，能识别或连接 Wi-Fi 不代表能在 5 GHz 发射热点。 |
| 系统 | 一代电源管理 `pcat-mgr`、CPU 调频、ttyd 网页终端、定时重启、UPnP、文件管理、DiskMan、iStore、Docker、Compose 和 Dockerman。定时重启需自行设定。 |

## GitHub Actions 构建

1. 将本仓库配置推送到 GitHub 默认分支，在 **Actions → Build ImmortalWrt for Photonicat → Run workflow** 手动启动。默认只编译，成功后在本次运行的 **Artifacts** 下载 `NexCPE-photonicat-r运行编号`。编译失败时可查看失败步骤和同名 `-logs` 诊断包。
2. 构建使用 [ImmortalWrt v25.12.2](https://github.com/immortalwrt/immortalwrt/tree/v25.12.2)，校验提交 `4fc16f2985a358bd43bb522e43f05395fcbd6ed5`。`diy-part1.sh` 在原版 feeds 上增加固定提交的外部包，`prepare.py` 校验 QuickStart 官方归档并同步前后端。`Update Checker` 仅检查此标签，不跟踪开发分支。
3. 需要发布并提供在线升级时，手动构建时勾选 **发布到 GitHub Releases**。`Update Checker` 触发的构建也会发布。发布在独立任务中执行，发布失败不影响已上传的固件。

**无需创建任何 Secret 或个人令牌。** GitHub 不允许自建以 `GITHUB_` 开头的 Secret。工作流使用平台自动签发的 `${{ github.token }}`，仅在发布和触发构建步骤中映射为 `GH_TOKEN` 供 GitHub CLI 使用，令牌不会写入固件。编译任务只申请 `contents: read`；发布和更新检查需要仓库或组织允许 `contents: write`。只读仓库请直接手动运行构建，不勾选发布。

构建目录为 `bin/targets/rockchip/armv8/`，包含两种镜像，按需选一种：

- `immortalwrt-25.12.2-rockchip-armv8-ariaboard_photonicat-squashfs-sysupgrade.img.gz`：只读系统加可写覆盖层。
- `immortalwrt-25.12.2-rockchip-armv8-ariaboard_photonicat-ext4-sysupgrade.img.gz`：可写 ext4 根文件系统。

**刷机前请备份。** 这里生成的是 ImmortalWrt 磁盘镜像，不是厂商 SDK 的 `rockdev/pack/*.img` 线刷包。不要照搬厂商文档的 `upgrade_tool uf` 命令。若当前运行的是原厂固件，应先确认引导程序和分区布局兼容，不要强制升级。

## eMMC 与在线升级

- 首次启动时，仅对从非可移除 eMMC 第 2 分区启动、匹配本构建 MBR 双分区布局的设备扩容。初始内核分区 64 MiB、根分区 1024 MiB。扩容使用剩余空间，**不要在未分区空间存放数据**。SD 卡、其他布局和有额外分区的设备会跳过。若更改分区大小，须同步调整 `files/lib/preinit/78_nexcat_emmc` 的布局检查。
- ext4 在线扩展根文件系统；SquashFS 在首次创建可写层之前扩大分区。用 `lsblk` 和 `df -h` 核对实际容量。若内核未能立即刷新分区表，需重启并再次核对。SquashFS 的 Docker 数据默认放在 `/overlay/docker`，ext4 放在 `/opt/docker`。
- 在 LuCI「系统 → 备份/升级」选择 **检查并下载在线升级**。它读取构建仓库的公开 GitHub 最新 Release，匹配 `photonicat-v版本-r运行编号` 和当前文件系统，校验 GitHub 资产 SHA256，再复用 LuCI 的设备校验、`sysupgrade --test` 及手动确认。不会自动刷机。只有更新的工作流运行编号才可在线升级；私有仓库或无法访问 GitHub 时请手动上传。
- **升级前务必另行备份 Docker 数据和个人文件。** 扩容后分区大小与下载的镜像不同，Rockchip 升级程序可能重写整盘；「保留配置」不等于保留容器、镜像及数据卷。

## 内核来源

厂商[编译文档](https://wiki.photonicat.cn/Photonicat_%E7%BC%96%E8%AF%91_OpenWRT,_Debian)中的 [RK3568 SDK](https://github.com/photonicat/rockchip_rk3568_linux_sdk/tree/openwrt) 使用[厂商 Linux 5.10.110](https://github.com/photonicat/rockchip_rk3568_kernel/tree/2895b5f9850a5cbeeb315037bd2f56e91948972e)。本项目使用 ImmortalWrt 的 [Rockchip 原生设备配置](https://github.com/immortalwrt/immortalwrt/blob/v25.12.2/target/linux/rockchip/image/armv8.mk)、Linux 6.12.103、[设备树补丁](https://github.com/immortalwrt/immortalwrt/tree/v25.12.2/target/linux/rockchip/patches-6.12) 和配套 U-Boot，不混用两套内核及其模块。

基于 [P3TERX/Actions-OpenWrt](https://github.com/P3TERX/Actions-OpenWrt) 模板，保留原 [MIT 许可](LICENSE)。外部组件使用各自许可，特别注意 [QModem 的非商业使用限制](https://github.com/FUjr/QModem/blob/cf4185da37e4b4c55d91508b359baaccb0ed8a86/LICENSE)。
