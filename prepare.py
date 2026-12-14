import hashlib
import json
import re
import subprocess
from pathlib import Path


def replace(path, original, replacement):
    path = Path(path)
    text = path.read_text()
    if replacement in text:
        return
    if text.count(original) != 1:
        raise RuntimeError(f"Unexpected source in {path}: {original}")
    path.write_text(text.replace(original, replacement))


def quickstart_web():
    makefile = Path('package/nexcat/quickstart/Makefile').read_text()
    version = re.search(r'^PKG_VERSION:=(\d[\d.]+)$', makefile, re.M)[1]
    checksum = re.search(r'^PKG_HASH:=([a-f0-9]{64})$', makefile, re.M)[1]
    archive = Path(f'dl/quickstart-binary-{version}.tar.gz')
    archive.parent.mkdir(exist_ok=True)
    if not archive.exists():
        url = f'https://github.com/istoreos/quickstart/releases/download/v{version}/{archive.name}'
        subprocess.run(['curl', '-fLsS', '--retry', '3', '-o', archive, url], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != checksum:
        raise RuntimeError('QuickStart archive checksum mismatch')
    frontend = Path('package/nexcat/luci-app-quickstart')
    prefix = f'quickstart-binary-{version}'
    subprocess.run(['tar', '-xzf', archive, '-C', frontend / 'htdocs', '--strip-components=2',
                    f'{prefix}/web/luci-static/quickstart'], check=True)
    manifest = subprocess.check_output(['tar', '-xOzf', archive, f'{prefix}/MANIFEST'], text=True)
    assets = re.search(r'^asset_version=([\w.-]+)$', manifest, re.M)[1]
    replace(frontend / 'luasrc/view/quickstart/main.htm', '0.17.1-rc20261028-release-6fb1035f6307', assets)


def modem_support():
    feed = Path('feeds/qmodem/application')
    database = feed / 'qmodem/files/usr/share/qmodem/modem_support.json'
    profiles = json.loads(database.read_text())['modem_support']['usb']
    required_modes = {
        'srm825': ('meig', {'rndis', 'ecm'}),
        'fm650-cn': ('fibocom', {'rndis', 'ecm', 'mbim'}),
    }
    for model, (vendor, modes) in required_modes.items():
        profile = profiles[model]
        if profile['manufacturer'] != vendor:
            raise RuntimeError(f'Unexpected USB vendor for {model}')
        missing = modes.difference(profile['modes'])
        if missing:
            raise RuntimeError(f'Missing USB modes for {model}: {sorted(missing)}')
    config = feed / 'qmodem/files/etc/config/qmodem'
    replace(config, "option enable_pcie_scan '1'", "option enable_pcie_scan '0'")
    replace(config, 'option try_preset_pcie "1"', 'option try_preset_pcie "0"')
    replace(config, "option start_delay '0'", "option start_delay '15'")
    replace(feed / 'qmodem/files/etc/init.d/qmodem_init',
            '/usr/share/qmodem/modem_scan.sh scan >/dev/null',
            '/usr/share/qmodem/modem_scan.sh scan usb >/dev/null')
    replace(feed / 'modem_scan/src/modem_scand.c',
            'else if (strstr(lower, "fm350-gl"))',
            '''else if (strstr(lower, "fm650cn") || strstr(lower, "fm650-cn")) snprintf(name, len, "fm650-cn");
\telse if (strstr(lower, "srm825n")) snprintf(name, len, "srm825n");
\telse if (strstr(lower, "srm825")) snprintf(name, len, "srm825");
\telse if (strstr(lower, "fm350-gl"))''')


def wireless_defaults():
    wireless = Path('package/network/config/wifi-scripts/files')
    replace(wireless / 'sbin/wifi', 'wifi_config() {\n\tucode /usr/share/hostap/wifi-detect.uc',
            '''wifi_config() {
\tif [ -z "$(uci -q get 'wireless.@wifi-device[0].country')" ] && iw reg get | grep -q '^country 00:'; then
\t\tiw reg set CN && sleep 1
\tfi
\tucode /usr/share/hostap/wifi-detect.uc''')
    detect = wireless / 'usr/share/hostap/wifi-detect.uc'
    replace(detect, 'let freq = freq_match[0];', '''let freq = filter(freq_match, (entry) => !entry.no_ir && !entry.radar)[0];''')
    replace(detect, 'if (freq.disabled)', 'if (freq.disabled || freq.no_ir || freq.radar)')
    config = wireless / 'lib/wifi/mac80211.uc'
    replace(config, '[ "60G", "6G", "5G", "2G" ]', '[ "5G", "2G" ]')
    replace(config, 'filter(bands_order, (b) => radio.bands[b])[0]',
            'filter(bands_order, (b) => radio.bands[b]?.default_channel > 0)[0]')
    replace(config, 'const htmode_order = [ "EHT", "HE", "VHT", "HT" ];',
            'const htmode_order = [ "HE80", "VHT80", "HE40", "VHT40", "HT40", "HE20", "VHT20", "HT20" ];')
    replace(config, '''let width = band.max_width;
\t\tif (band_name == "2G")
\t\t\twidth = 20;
\t\telse if (width > 80)
\t\t\twidth = 80;

\t\tlet htmode = filter(htmode_order, (m) => band[lc(m)])[0];
\t\tif (htmode)
\t\t\thtmode += width;
\t\telse
\t\t\thtmode = "NOHT";''', '''let htmode = filter(htmode_order, (mode) =>
\t\t\t(mode in band.modes) && (band_name != "2G" || substr(mode, -2) == "20"))[0] ?? "NOHT";''')
    replace(config, 'let country, encryption, defaults, num_global_macaddr;',
            '''let suffix = uc(substr(replace(macaddr, /:/g, ""), -6));
\t\tlet ssid = `NexCat-${uc(band_name)}-${suffix}`;
\t\tlet key = substr(replace(readfile("/proc/sys/kernel/random/uuid"), /-/g, ""), 0, 16);
\t\tif (length(key) != 16)
\t\t\tcontinue;
\t\tlet country, encryption, defaults, num_global_macaddr;''')
    replace(config, '${defaults?.ssid || "ImmortalWrt"}', '${ssid}')
    replace(config, '${defaults?.encryption || encryption}', 'psk2')
    replace(config, '${defaults?.key || ""}', '${key}')


def online_upgrade():
    module = Path('feeds/luci/modules/luci-mod-system')
    flash = module / 'htdocs/luci-static/resources/view/system/flash.js'
    replace(flash, "handleSysupgrade(storage_size, has_rootfs_data, ev) {\n\t\treturn ui.uploadFile('/tmp/firmware.bin', ev.target.firstChild)",
            """handleSysupgrade(storage_size, has_rootfs_data, ev, source) {
\t\tconst online = source === 'nexcat';
\t\tconst label = ev.target.firstChild.data;
\t\tconst image = online ? fs.exec_direct('/usr/sbin/nexcat-update', [], 'json').then(reply => {
\t\t\tif (reply.error) throw new Error(reply.error);
\t\t\treturn reply;
\t\t}) : ui.uploadFile('/tmp/firmware.bin', ev.target.firstChild);
\t\tif (online) ui.showModal('NexCPE 在线升级', [ E('p', { 'class': 'spinning' }, '正在检查版本并校验固件…') ]);
\t\treturn image""")
    replace(flash, 'const opts = {\n\t\t\t\t    keep',
            """if (online && (!res[1].valid || res[2].code !== 0))
\t\t\t\t\tthrow new Error('设备或镜像检查失败，已停止升级。');
\t\t\t\tconst opts = {
\t\t\t\t    keep""")
    replace(flash, 'body.push(E(\'p\', _("The flash image was uploaded.',
            """if (online) body.push(E('p', {}, [ 'NexCPE · ' + res[0].release + ' · ' + res[0].filesystem ]));
\t\t\t\tbody.push(E('p', _("The flash image was uploaded.""")
    replace(flash, "\t\t\t\tbtn.firstChild.data = _('Flash image...');", "\t\t\t\tbtn.firstChild.data = label;")
    replace(flash, "ui.showModal(_('Flash image?'), body);\n\t\t\t}, this, ev.target))\n\t\t\t.catch(function(e) { ui.addNotification",
            "ui.showModal(_('Flash image?'), body);\n\t\t\t}, this, ev.target))\n\t\t\t.catch(function(e) { if (online) ui.hideModal(); ui.addNotification")
    replace(flash, 'o.onclick = L.bind(this.handleSysupgrade, this, storage_size, has_rootfs_data);',
            '''o.onclick = L.bind(this.handleSysupgrade, this, storage_size, has_rootfs_data);

\t\t\to = ss.option(form.Button, 'nexcat', 'NexCPE');
\t\t\to.inputstyle = 'action';
\t\t\to.inputtitle = '检查并下载在线升级…';
\t\t\to.onclick = ev => this.handleSysupgrade(storage_size, has_rootfs_data, ev, 'nexcat');''')
    acl = module / 'root/usr/share/rpcd/acl.d/luci-mod-system.json'
    permissions = json.loads(acl.read_text())
    write = permissions['luci-mod-system-flash']['write']
    if 'exec' not in write['cgi-io']:
        write['cgi-io'].append('exec')
    write['file']['/usr/sbin/nexcat-update'] = ['exec']
    acl.write_text(json.dumps(permissions, indent='\t') + '\n')


quickstart_web()
modem_support()
wireless_defaults()
online_upgrade()
replace('package/base-files/files/bin/config_generate', ".hostname='ImmortalWrt'", ".hostname='NexCPE'")
replace('feeds/luci/modules/luci-base/root/etc/config/luci',
        'option mediaurlbase /luci-static/bootstrap', 'option mediaurlbase /luci-static/aurora')
replace('feeds/luci/modules/luci-base/root/www/index.html', 'URL=cgi-bin/luci/"', 'URL=cgi-bin/luci/admin/quickstart"')
replace('feeds/luci/modules/luci-base/root/www/index.html', 'href="cgi-bin/luci/"', 'href="cgi-bin/luci/admin/quickstart"')
replace('feeds/packages/net/mwan3/files/etc/config/mwan3',
        "config interface 'wan'\n\toption enabled '1'", "config interface 'wan'\n\toption enabled '0'")
for makefile in ['package/Makefile', 'include/image.mk']:
    replace(makefile, '$(TOPDIR)/files)\n', '$(TOPDIR)/files,mwan3)\n')
