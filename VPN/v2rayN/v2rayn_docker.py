#!/usr/bin/env python3
"""Ubuntu desktop amd64 + local Docker, Python >= 3.8. Run as your desktop user.
--fetch also works with Python 3 on Windows. This file does not handle subscriptions.
"""
import argparse
import hashlib
import http.client
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
DATA = Path.home() / ".local" / "share" / "v2rayn-v2free-803"
CACHE = Path.home() / ".cache" / "v2rayn-v2free-803"
VERSION = "8.0.3"
RELEASE = "https://github.com/fqfqgo/v2rayN/releases/download/" + VERSION + "/"
FINGERPRINT = "A4A69C432C532A5F21D0B6EE14162A209ADA306B"
DEB = "v2rayN-linux-64.deb"
SIG = DEB + ".sig"
KEY = "v2rayN-public-key.asc"
BASE = "ubuntu-base-24.04.5-base-amd64.tar.gz"
BASE_SITES = (
    "https://mirror.iscas.ac.cn/ubuntu-cdimage/ubuntu-base/releases/24.04/release/",
    "https://mirrors.huaweicloud.com/ubuntu-cdimage/ubuntu-base/releases/24.04/release/",
    "https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/",
)
MIRRORS = {
    "tuna": "https://mirrors.tuna.tsinghua.edu.cn/ubuntu",
    "ustc": "https://mirrors.ustc.edu.cn/ubuntu",
    "ubuntu": "https://archive.ubuntu.com/ubuntu",
}
# GitHub release asset digests and Canonical ubuntu-base SHA256SUMS.
HASHES = {
    DEB: "f5ae44dec7e201d5e798ea4f4f173e89fbfeb671fa3d61198381da7df5a1a67f",
    SIG: "bae098cb3b143a2d14a35692ecb9ac7a33b8cd5e1e15d7f3e19931176c32b029",
    BASE: "e77b6f10c2590cef872b33ee9f635a0e3fd1f57fb074c0e52b5c7f56147a0c86",
}
LIMIT = {DEB: 150 * 1024**2, SIG: 65536, KEY: 1024**2, BASE: 90 * 1024**2}
LABEL = "local.v2rayn.fqfqgo.803.uid"


def say(*msg):
    print(*msg, flush=True)


def run(args, **kw):
    return sp.run([str(x) for x in args], check=True, **kw)


def private_dir(path):
    if path.is_symlink():
        raise RuntimeError("拒绝把符号链接用作数据目录 " + str(path))
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.stat().st_uid != os.getuid():
        raise RuntimeError("目录所有者与当前用户不同 " + str(path))
    path.chmod(0o700)
    return path


def prepare_home(data):
    """Make XDG directories in the host bind mount, including on first launch."""
    home = private_dir(private_dir(data) / "home")
    # .NET GetFolderPath(LocalApplicationData) can return "" before XDG_DATA_HOME
    # exists. v2rayN needs the directory before it initializes its file logger.
    share = private_dir(private_dir(home / ".local") / "share")
    app = private_dir(share / "v2rayN")
    for path in (app / "guiLogs", app / "guiConfigs", home / ".config", home / ".cache"):
        private_dir(path)
    return home


def log_hint(home):
    logs = home / ".local" / "share" / "v2rayN" / "guiLogs"
    latest = max(logs.glob("????-??-??.txt"), default=None)
    if latest is not None:
        say("最近的 GUI 日志文件", latest)
    else:
        say("暂未找到 GUI 日志，预期位置", logs)


def validate(path, name):
    if not path.is_file() or not 0 < path.stat().st_size <= LIMIT[name]:
        raise ValueError("文件不存在或大小不符 " + str(path))
    if name == KEY:
        if b"-----BEGIN PGP PUBLIC KEY BLOCK-----" not in path.read_bytes():
            raise ValueError("公钥格式错误 " + str(path))
        return
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
    if sha.hexdigest() != HASHES[name]:
        raise ValueError("SHA-256 不匹配，已停止。请移走旧文件并核对版本及来源 " + str(path))


def obtain(name, dest):
    # Only explicit release assets are downloaded. Never overwrite a user's file.
    for f in (HERE / name, dest / name):
        if f.exists():
            validate(f, name)
            say("使用本地文件", f)
            return f
    sites = BASE_SITES if name == BASE else (RELEASE,)
    for site in sites:
        part = None
        say("下载", site + name)
        try:
            req = urllib.request.Request(site + name, headers={"User-Agent": "v2rayN-local-setup/1.0"})
            with urllib.request.urlopen(req, timeout=25) as response:
                if not response.geturl().startswith("https://"):
                    raise ValueError("拒绝非 HTTPS 下载")
                with tempfile.NamedTemporaryFile(dir=str(dest), delete=False) as out:
                    part = Path(out.name)
                    for block in iter(lambda: response.read(256 * 1024), b""):
                        if out.tell() + len(block) > LIMIT[name]:
                            raise ValueError("下载文件过大")
                        out.write(block)
            validate(part, name)
            part.replace(dest / name)
            return dest / name
        except (OSError, ValueError, http.client.HTTPException) as e:
            say("下载未完成", e)
        finally:
            if part is not None and part.exists():
                part.unlink()
    raise RuntimeError("请从上述地址或对应发布页获取 " + name + "，与脚本放在同一目录后重试。")


def verify_signature(files, keyring):
    keyring.mkdir(mode=0o700)
    gpg = ["gpg", "--homedir", keyring, "--no-options", "--batch", "--no-tty",
           "--no-auto-key-retrieve"]
    run(gpg + ["--import", files[KEY]])
    result = run(gpg + ["--status-fd", "1", "--verify", files[SIG], files[DEB]], stdout=sp.PIPE)
    good = False
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        fields = line.split()
        if fields[:2] == ["[GNUPG:]", "VALIDSIG"] and len(fields) >= 11:
            good = good or FINGERPRINT in (fields[2], fields[-1])
        if len(fields) > 1 and fields[1] in ("EXPKEYSIG", "EXPSIG", "REVKEYSIG", "BADSIG", "ERRSIG"):
            raise RuntimeError("GPG 签名失效或无效，已停止。")
    if not good:
        raise RuntimeError("签名公钥指纹与 fqfqgo 公布的指纹不一致，已停止。")
    say("安装包签名验证通过，签名密钥对应的指纹为", FINGERPRINT)


DOCKERFILE = r"""FROM scratch
ADD rootfs.tar.gz /
ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LANG=C.UTF-8
ARG MIRROR
ARG LOCAL_UID
ARG LOCAL_GID
COPY ca-bundle.crt /etc/ssl/certs/ca-certificates.crt
COPY v2rayN-linux-64.deb /tmp/v2rayN-linux-64.deb
RUN set -eu; \
    chmod 1777 /tmp; chmod 0644 /etc/ssl/certs/ca-certificates.crt /tmp/v2rayN-linux-64.deb; \
    test -s /usr/share/keyrings/ubuntu-archive-keyring.gpg; \
    mkdir -p /etc/apt/sources.list.d; \
    if [ -e /etc/apt/sources.list.d/ubuntu.sources ]; then mv /etc/apt/sources.list.d/ubuntu.sources /etc/apt/ubuntu.sources.orig; fi; \
    for suite in noble noble-updates noble-security; do \
        echo "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] $MIRROR $suite main universe"; \
    done > /etc/apt/sources.list; \
    printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d; chmod 0755 /usr/sbin/policy-rc.d; \
    printf 'Acquire::Retries "2";\nAcquire::https::Timeout "30";\n' > /etc/apt/apt.conf.d/85timeouts; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get -o APT::Update::Error-Mode=any update; \
    apt-get -y --no-install-recommends install /tmp/v2rayN-linux-64.deb \
      ca-certificates dbus-x11 dbus-daemon libgtk-3-0t64 libayatana-appindicator3-1 \
      libsecret-1-0 libx11-6 libx11-xcb1 libxext6 libxi6 libxrandr2 libxcursor1 \
      libxrender1 libxtst6 libxkbcommon-x11-0 libsm6 libice6 libgdiplus libfontconfig1 \
      libgl1 libglx-mesa0 libegl1 libegl-mesa0 libgl1-mesa-dri libicu74 libgssapi-krb5-2 \
      libssl3t64 libsqlite3-0 zlib1g libstdc++6 fonts-noto-cjk fonts-dejavu-core \
      adwaita-icon-theme iproute2 procps xclip passwd libnss3; \
    apt-get -y --no-install-recommends upgrade; \
    apt-get check; \
    test -x /opt/v2rayN/v2rayN; \
    if [ ! -x /usr/bin/v2rayn ]; then ln -s /opt/v2rayN/v2rayN /usr/bin/v2rayn; fi; \
    find /opt/v2rayN -type f \( -iname xray -o -iname sing-box -o -iname mihomo -o -iname v2ray -o -iname hysteria -o -iname tuic-client \) -print -exec chmod 0755 '{}' +; \
    if ! getent group "$LOCAL_GID" >/dev/null; then groupadd -g "$LOCAL_GID" v2local; fi; \
    useradd -M -o -u "$LOCAL_UID" -g "$LOCAL_GID" -d /home/v2user -s /bin/bash v2user; \
    install -d -m 0700 -o "$LOCAL_UID" -g "$LOCAL_GID" /home/v2user /tmp/v2runtime; \
    apt-get clean; rm -f /tmp/v2rayN-linux-64.deb; rm -rf /var/lib/apt/lists/*
ENV HOME=/home/v2user USER=v2user LOGNAME=v2user XDG_RUNTIME_DIR=/tmp/v2runtime \
    XDG_CONFIG_HOME=/home/v2user/.config XDG_DATA_HOME=/home/v2user/.local/share \
    XDG_CACHE_HOME=/home/v2user/.cache XAUTHORITY=/tmp/v2auth GDK_BACKEND=x11 \
    LIBGL_ALWAYS_SOFTWARE=1 NO_AT_BRIDGE=1 DOTNET_CLI_TELEMETRY_OPTOUT=1
WORKDIR /opt/v2rayN
USER v2user
CMD ["dbus-run-session", "--", "/usr/bin/v2rayn"]
"""


def connect():
    engine = "/usr/bin/docker"
    if not Path(engine).is_file():
        raise RuntimeError("请先执行 sudo apt install docker.io，再执行 sudo systemctl start docker")
    cmd = [engine, "--host=unix:///var/run/docker.sock"]
    if not os.access("/var/run/docker.sock", os.R_OK | os.W_OK):
        cmd = ["sudo"] + cmd
    say("检查本机 Docker 服务")
    run(cmd + ["info", "--format", "Docker {{.ServerVersion}} / {{.OSType}} / {{.Architecture}}"])
    return cmd


def xauth_data():
    display = os.environ.get("DISPLAY", "")
    match = re.fullmatch(r"(?:unix)?:(\d+)(?:\.\d+)?", display)
    if not match or not Path("/tmp/.X11-unix/X" + match.group(1)).is_socket():
        raise RuntimeError("当前没有本地 X11/XWayland 显示。请在 NUC 图形桌面按 Ctrl+Alt+T 后运行。")
    rows = run(["xauth", "nlist", display], stdout=sp.PIPE).stdout.splitlines()
    rows = [b"ffff" + r[4:] for r in rows if len(r) > 4]
    if not rows:
        raise RuntimeError("未找到当前 DISPLAY 的 X11 凭据。请在登录桌面中以普通用户运行，检查 xauth info。")
    return display, b"\n".join(rows) + b"\n"


def build(cmd, image, uid, gid, args):
    cache = private_dir(CACHE)
    with tempfile.TemporaryDirectory(prefix="v2n-build-", dir=str(cache)) as tmp:
        stage = Path(tmp)
        context = stage / "context"
        context.mkdir(mode=0o700)
        files = {}
        for name in (KEY, SIG, DEB, BASE):
            source = obtain(name, cache)
            target = context / ("rootfs.tar.gz" if name == BASE else name)
            if name in (SIG, KEY):
                target = stage / name
            shutil.copyfile(source, target)
            validate(target, name)
            files[name] = target
        say("已核对 Ubuntu Base、v2rayN 和签名文件的 SHA-256。")
        # Use a short path for the temporary GnuPG socket and keep the keyring outside the build.
        with tempfile.TemporaryDirectory(prefix="v2n-key-") as keytmp:
            verify_signature(files, Path(keytmp) / "gpg")
        ca = sorted(Path("/usr/share/ca-certificates/mozilla").glob("*.crt"))
        if not ca:
            raise RuntimeError("缺少系统公共 CA 根证书。请先安装 ca-certificates。")
        (context / "ca-bundle.crt").write_bytes(b"\n".join(p.read_bytes() for p in ca))
        (context / "Dockerfile").write_bytes(DOCKERFILE.encode("utf-8"))
        opts = ["--no-cache"] if args.rebuild else []
        say("开始本地构建 Ubuntu 24.04 容器，容器 APT 源为", MIRRORS[args.mirror])
        try:
            run(cmd + ["build", "--network=host", "--tag", image, "--build-arg",
                       "LOCAL_UID=" + uid, "--build-arg", "LOCAL_GID=" + gid,
                       "--build-arg", "MIRROR=" + MIRRORS[args.mirror]] + opts + [context])
        except sp.CalledProcessError:
            say("如上方为容器内 APT 连接失败，可换源重试，例如 python3 v2rayn_docker.py --mirror ustc --rebuild")
            raise


def stop(cmd, name, uid):
    prefix = cmd + ["ps", "-q", "--filter", "name=^/" + name + "$", "--filter", "label=" + LABEL + "=" + uid]
    ident = run(prefix, stdout=sp.PIPE).stdout.decode().strip()
    if ident:
        run(cmd + ["stop", "--time=10", ident])
    else:
        say("没有找到本脚本启动的运行中容器。")


def runtime(cmd, image, name, uid, gid, home, auth, display):
    def bind(source, target, ro=True):
        if "," in str(source):
            raise RuntimeError("Docker 挂载目录名不能包含英文逗号 " + str(source))
        return ["--mount", "type=bind,src=" + str(source) + ",dst=" + target + (",readonly" if ro else "")]
    return (cmd + ["run", "--rm", "--init", "--name", name, "--label", LABEL + "=" + uid,
                   "--pull=never", "--network=host", "--cap-drop=ALL",
                   "--security-opt=no-new-privileges", "--user", uid + ":" + gid,
                   "--shm-size=256m", "-e", "DISPLAY=" + display]
            + bind("/tmp/.X11-unix", "/tmp/.X11-unix")
            + bind(auth, "/tmp/v2auth")
            + bind(home, "/home/v2user", False) + [image])


def main():
    parser = argparse.ArgumentParser(description="V2Free / fqfqgo v2rayN 8.0.3，Ubuntu amd64 桌面本地 Docker 启动器")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--fetch", action="store_true", help="仅下载四个文件到脚本所在目录，可在 Windows 上运行")
    action.add_argument("--check", action="store_true", help="仅检查 Docker 和桌面环境，不下载、不构建")
    action.add_argument("--stop", action="store_true", help="停止当前用户由本脚本启动的容器")
    action.add_argument("--rebuild", action="store_true", help="重新构建镜像再启动，保留个人配置")
    parser.add_argument("--mirror", choices=sorted(MIRRORS), default="tuna", help="构建容器时的 Ubuntu 软件源")
    args = parser.parse_args()
    if args.fetch:
        say("下载来源", RELEASE)
        for name in (KEY, SIG, DEB, BASE):
            obtain(name, HERE)
        say("四个文件已备齐。请将它们和脚本一起复制到 NUC。GPG 签名会在 Linux 构建前验证。")
        return
    if sys.platform != "linux" or platform.machine().lower() not in ("x86_64", "amd64"):
        raise RuntimeError("请在 Ubuntu amd64 桌面运行。其他机器可使用 --fetch 准备下载文件。")
    if os.geteuid() == 0:
        raise RuntimeError("请勿 sudo python3，请在图形桌面中用普通用户运行。需要时脚本会单独为 Docker 调用 sudo。")
    os.umask(0o077)
    uid, gid = str(os.getuid()), str(os.getgid())
    name = "v2rayn-v2free-803-" + uid
    image = "localhost/v2rayn-v2free:8.0.3-u" + uid + "-g" + gid
    cmd = connect()
    if args.stop:
        stop(cmd, name, uid)
        return
    for tool in ("xauth", "gpg"):
        if not shutil.which(tool):
            raise RuntimeError("缺少 " + tool + "，请执行 sudo apt install xauth gnupg")
    display, cookies = xauth_data()
    say("本地桌面", display, "的 X11 凭据可用。")
    present = sp.run(cmd + ["image", "inspect", image], stdout=sp.DEVNULL, stderr=sp.DEVNULL).returncode == 0
    if args.check:
        say("预检通过。", "已有本地镜像。" if present else "首次启动时会构建镜像。")
        return
    if args.rebuild or not present:
        say("使用 fqfqgo 分支的安装包，请确认它和你的服务商所提供的下载来源一致。")
        say("下载来源", RELEASE)
        build(cmd, image, uid, gid, args)
    home = prepare_home(DATA)
    say("个人配置目录", home)
    with tempfile.TemporaryDirectory(prefix="v2n-x-") as tmp:
        auth = Path(tmp) / "Xauthority"
        auth.touch(mode=0o600)
        run(["xauth", "-f", auth, "nmerge", "-"], input=cookies)
        if auth.stat().st_size == 0:
            raise RuntimeError("无法创建会话凭据。")
        say("正在启动 v2rayN，请保持终端打开。可在另一终端运行 python3 v2rayn_docker.py --stop")
        started = time.monotonic()
        try:
            run(runtime(cmd, image, name, uid, gid, home, auth, display))
        except sp.CalledProcessError:
            log_hint(home)
            raise
        elapsed = time.monotonic() - started
        if elapsed < 5:
            say("容器在 %.2f 秒内退出（退出码 0），v2rayN 没有持续运行。" % elapsed)
            log_hint(home)
        else:
            say("v2rayN 容器已退出。")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("操作已中断。如程序还在运行，可执行 python3 v2rayn_docker.py --stop")
    except sp.CalledProcessError as err:
        sys.exit("命令执行失败，退出码 " + str(err.returncode) + "。请查看上方首个错误。")
    except (ValueError, RuntimeError, OSError) as err:
        sys.exit("停止运行。" + str(err))
