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
