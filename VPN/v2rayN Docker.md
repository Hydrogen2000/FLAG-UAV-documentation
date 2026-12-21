# 基于Docker在Ubuntu 20.04.6LTS系统下使用v2rayN

梯子订阅：v2free.net

软件版本：v2rayN 8.0.3 (v2free定制版本) https://github.com/fqfqgo/v2rayN/releases/tag/8.0.3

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



















