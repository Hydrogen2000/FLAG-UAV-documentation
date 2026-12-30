# 基于 Docker 使用 v2rayN

代理订阅网站：v2free.net

代理软件版本：v2rayN 8.0.3 (v2free 定制版本) https://github.com/fqfqgo/v2rayN/releases/tag/8.0.3

由于代理软件的最低版本已经无法支持 Ubuntu 20.04.6LTS 环境，因此尝试通过 Docker 构建 Ubuntu 24.04 容器，运行代理软件。有三个关键：

1. 使容器与主机共享网络命名空间，主机可以直接访问代理地址；
  
2. 将容器内的软件连接到主机显示服务，可以直接在主机图形化界面访问；

3. 将容器目录挂载到主机目录，软件内保存的订阅、设置，即使容器关闭也能保留。

<img src="/VPN/images/v2rayn_docker_frame.png" width="600">

## 一、环境检查

检查 Ubuntu 发行版本：

```bash
lsb_release -a
```

预期输出：

> No LSB modules are available.
> 
> Distributor ID:	Ubuntu
>
> Description:	Ubuntu 20.04.6 LTS
>
> Release:	20.04
>
> Codename:	focal

检查处理器架构：

```bash
uname -m
```

预期输出：

> x86_64

检查 GNU C 标准库版本：

```bash
ldd --version | head -n 1
```

预期输出：

> ldd (Ubuntu GLIBC 2.31-0ubuntu9.9) 2.31

检查图形化界面显示环境：

```bash
echo $DISPLAY
```

预期输出应该非空，如：

> :1

检查当前软件包依赖完整：

```bash
sudo apt-get check
```

预期输出：

> 正在读取软件包列表... 完成
>
> 正在分析软件包的依赖关系树       
>
> 正在读取状态信息... 完成 

## 一、Docker 安装启动

安装 Docker 和依赖：

```bash
sudo apt update
sudo apt install docker.io xauth python3 curl ca-certificates gnupg
```

启动 Docker 服务：

```bash
sudo systemctl enable --now docker
```

检查 Docker 信息：

```bash
sudo docker info --format '{{.ServerVersion}}'
```

预期输出：

> 26.1.3


## 二、脚本配置容器环境 (感谢GPT大人)

下载 v2rayn_docker.py 文件，到保存目录执行——

环境预检：

```bash
python3 v2rayn_docker.py --check
```

预期输出：

> 检查本机 Docker 服务
> 
> Docker 26.1.x / linux / x86_64
> 
> 本地桌面 :1 的 X11 凭据可用。
>
> 预检通过。首次启动时会构建镜像。

正式构建容器并启动：

```bash
python3 v2rayn_docker.py
```

首次运行，会依次完成：下载 Ubuntu 24.04 基础文件系统，下载 v2rayN 8.0.3 安装包、公钥和签名文件，校验文件完整性及发布者签名，构建 Docker 镜像，使用 Ubuntu 软件源安装容器内部依赖，创建本地配置目录，启动 v2rayN 图形化界面。配置正常将会保持终端运行，图形化界面打开。

考虑到，在完成本配置前，连接 github 也可能因为没代理失败。替代方案是提前将以下 4 个文件下载、拷贝到与 v2rayn_docker.py 同目录下，再运行指令。下载地址为：

deb 安装包：https://github.com/fqfqgo/v2rayN/releases/download/8.0.3/v2rayN-linux-64.deb

安装包签名：https://github.com/fqfqgo/v2rayN/releases/download/8.0.3/v2rayN-linux-64.deb.sig

GPG 公钥：https://github.com/fqfqgo/v2rayN/releases/download/8.0.3/v2rayN-public-key.asc

Ubuntu 24.04 容器基础环境：https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/ubuntu-base-24.04.5-base-amd64.tar.gz

以上文件也已保存到 BIT-FLAG 网盘。

## 三、v2rayN 使用

配置代理软件参考 v2free 官方教程文档：https://v2free.net/doc/#/Windows/V2free

终端使用代理：

```bash
export http_proxy=http://127.0.0.1:20171
export https_proxy=http://127.0.0.1:20171
export all_proxy=socks5h://127.0.0.1:20170
export HTTP_PROXY="$http_proxy"
export HTTPS_PROXY="$https_proxy"
export ALL_PROXY="$all_proxy"
```
**注意**：仅对当前终端有效，新开启终端需要重新输入指令。

终端清除代理：

```bash
unset http_proxy https_proxy all_proxy
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY
```


```sh
v2rayn() {
    case "$1" in
        on)
            sudo -v || return 1
            (cd ~/v2rayn_docker && python3 v2rayn_docker.py) &
            ;;
        off)
            (cd ~/v2rayn_docker && python3 v2rayn_docker.py --stop)
            ;;
        *)
            echo "Usage: v2rayn {on|off}"
            ;;
    esac
}

proxy() {
    local host="127.0.0.1"
    local port="10808"

    case "$1" in
        on)
            export http_proxy="http://${host}:${port}"
            export https_proxy="$http_proxy"
            export all_proxy="socks5h://${host}:${port}"

            export HTTP_PROXY="$http_proxy"
            export HTTPS_PROXY="$https_proxy"
            export ALL_PROXY="$all_proxy"

            export no_proxy="localhost,127.0.0.1,::1"
            export NO_PROXY="$no_proxy"

            echo -e "\033[31m Proxy ON  ${host}:${port}\033[0m"
            ;;

        off)
            unset http_proxy https_proxy all_proxy
            unset HTTP_PROXY HTTPS_PROXY ALL_PROXY
            unset no_proxy NO_PROXY

            echo -e "\033[34m Proxy OFF\033[0m"
            ;;

        status)
            if [[ -n "$http_proxy" ]]; then
                echo -e "\033[31m Proxy ON  ${http_proxy}\033[0m"
            else
                echo -e "\033[34m Proxy OFF\033[0m"
            fi
            ;;

        *)
            echo "Usage: proxy {on|off|status}"
            ;;
    esac
}
```
