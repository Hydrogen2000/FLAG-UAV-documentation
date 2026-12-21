# 基于Docker在Ubuntu 20.04.6LTS系统下使用v2rayN

梯子订阅：v2free.net

软件版本：v2rayN 8.0.3 (v2free定制版本) https://github.com/fqfqgo/v2rayN/releases/tag/8.0.3

## 一、环境检查

```bash
lsb_release -a
```

检查Ubuntu发行版本，输出如：

```console
No LSB modules are available.
Distributor ID:	Ubuntu
Description:	Ubuntu 20.04.6 LTS
Release:	20.04
Codename:	focal

> [!NOTE]
> The following output indicates a successful build.
>
> ```text
> Successfully built 91cf1fb21b96
> Successfully tagged localhost/v2rayn-v2free:8.0.3-u1000-g1000
> ```

```bash
uname -m
```
输出如：

x86_64

```bash
ldd --version | head -n 1
```

ldd (Ubuntu GLIBC 2.31-0ubuntu9.9) 2.31

```bash
echo $DISPLAY
```

:1

```bash
sudo apt-get check
```

正在读取软件包列表... 完成
正在分析软件包的依赖关系树       
正在读取状态信息... 完成 



















