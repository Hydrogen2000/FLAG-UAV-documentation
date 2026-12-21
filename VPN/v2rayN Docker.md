# 基于Docker在Ubuntu 20.04.6LTS系统下使用v2rayN

代理订阅网站：v2free.net

代理软件版本：v2rayN 8.0.3 (v2free定制版本) https://github.com/fqfqgo/v2rayN/releases/tag/8.0.3

由于代理软件的最低版本已经更新到无法支持Ubuntu 20.04.6LTS，因此尝试通过Docker构建Ubuntu 24.04容器，运行代理软件。有三个关键：

1. 使容器与主机共享网络命名空间，主机可以直接访问代理地址；
  
2. 将容器内的软件连接到主机显示服务，可以直接在主机图形化界面访问；

3. 将Docker目录挂载到主机目录，软件在容器内保存的订阅、设置，即使容器关闭也能保留。

## 一、环境检查

```bash
lsb_release -a
```

检查Ubuntu发行版本，输出如：


> No LSB modules are available.
> 
> Distributor ID:	Ubuntu
>
> Description:	Ubuntu 20.04.6 LTS
>
> Release:	20.04
>
> Codename:	focal


```bash
uname -m
```

检查处理器架构，输出如：

> x86_64

```bash
ldd --version | head -n 1
```

检查GNU C 标准库版本，输出如：

> ldd (Ubuntu GLIBC 2.31-0ubuntu9.9) 2.31

```bash
echo $DISPLAY
```

检查图形化界面显示环境，应该非空，输出如：

> :1

```bash
sudo apt-get check
```

检查当前软件包依赖完整，输出如：

> 正在读取软件包列表... 完成
>
> 正在分析软件包的依赖关系树       
>
> 正在读取状态信息... 完成 

## 二、Docker安装启动

安装Docker和依赖：

```bash
sudo apt update
sudo apt install docker.io xauth python3 curl ca-certificates gnupg
```

启动Docker服务：

```bash
sudo systemctl enable --now docker
```

检查Docker：

```bash
sudo docker info --format '{{.ServerVersion}}'
```

预期输出：

> 26


## 三、脚本配置容器环境 (感谢GPT大人)

下载v2rayn_docker.py文件，到保存目录下。

执行环境预检：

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

首次运行，会依次完成：下载 Ubuntu 24.04 基础文件系统，下载 v2rayN 8.0.3 安装包、公钥和签名文件，校验文件完整性及发布者签名，构建 Docker 镜像，使用 Ubuntu 软件源安装容器内部依赖，创建本地配置目录，启动 v2rayN 图形化界面。

考虑到，在完成本配置前，连接github也可能因为没代理失败。另一种方案是将以下4个文件下载到与v2rayn_docker.py同目录下，再运行指令。下载地址为：














