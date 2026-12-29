# PX4 Autopilot 固件开发

基于 PX4 v1.13.3

## 一、编译 PX4 飞控固件

### 1. 下载 PX4 源码

由于 PX4 工程大，很容易下载一半网络中断，强烈建议先配好**代理**。

网络顺畅的话，可以直接运行：

```bash
git clone https://github.com/PX4/PX4-Autopilot.git --branch v1.13.3
```

如果网络总中断，可以按照以下步骤，先只下载最新一次提交：

```bash
git clone https://github.com/PX4/PX4-Autopilot.git --branch v1.13.3 --depth 1
```

进入仓库不断补全之前的提交：

```bash
cd ~/PX4-Autopilot
git fetch --depth 1000
...
git fetch --unshallow 
```

`--depth` 参数按照网络状况选择，多次运行，逐渐增大，例如100 200 300...1000 2000 3000...

`--unshallow` 参数表示补全所有提交。

仓库补全后，再进行`git fetch`会显示**对于一个完整的仓库，参数 --unshallow 没有意义**。

### 2. 下载 PX4 子模块

```bash
cd ~/PX4-Autopilot
git submodule update --init --recursive
```

一定保证子模块下载完成，大部分固件编译失败原因都是子模块不全。多运行几次，子模块完整后指令应该**无输出**。

### 3. 修改 PX4 固件源码

默认设置下，mavlink 的传输频率被设置的较低，无法获得高频的状态反馈。需要修改**src/modules/mavlink/mavlink_main.cpp**文件，重点修改高频使用的以下几行：

```C
case MAVLINK_MODE_CONFIG:         // 使用 USB A-C 连接飞控应该修改的 case
    //...
	configure_stream_local("LOCAL_POSITION_NED", 100.0f);          // 30.0 -> 100.0，/mavros/local_position/pose EKF2 融合位姿
	//...
	configure_stream_local("ATTITUDE_QUATERNION", 100.0f);         // 50.0 -> 100.0，/mavros/imu/data IMU 数据
	//...
	configure_stream_local("ESC_STATUS", 100.0f);                  // 10.0 -> 100.0，/mavros/esc_status ESC 转速反馈
	//...
	configure_stream_local("HIGHRES_IMU", 100.0f);                 // 50.0 -> 100.0，/mavros/imu/data IMU 数据
```

除此之外，上传的修改后文件还删除/降低了部分不常用话题的频率，以减轻数据传输带宽压力。

最新发现，新批次 (V6C02) 生产的 Holybro Pixhawk 6C 更新了硬件选型，无法与 v1.13.3 固件兼容，会出现读不到 RC 通道、BMI088 IMU 驱动失效的问题，修改了以下几个文件以解决：

**/boards/px4/fmu-v6c/src/board_config.h**

```C
#define V6C00   HW_VER_REV(0x0,0x0)
#define V6C01   HW_VER_REV(0x0,0x1)
#define V6C02   HW_VER_REV(0x0,0x2)         // 增加 V6C02 硬件版本定义
#define V6C10   HW_VER_REV(0x1,0x0)
#define V6C11   HW_VER_REV(0x1,0x1)
#define V6C21   HW_VER_REV(0x2,0x1)
```

```C
#define BOARD_NUM_SPI_CFG_HW_VERSIONS 4         // 3 -> 4，SPI 数组长度，用以补充 V6C02 的硬件配置
```

**/boards/px4/fmu-v6c/src/manifest.c**

```C
{V6C00, hw_mft_list_v0600, arraySize(hw_mft_list_v0600)},
{V6C01, hw_mft_list_v0600, arraySize(hw_mft_list_v0600)},
{V6C02, hw_mft_list_v0600, arraySize(hw_mft_list_v0600)},         // 增加识别 V6C02 PX4IO 的硬件配置
{V6C10, hw_mft_list_v0610, arraySize(hw_mft_list_v0610)},
{V6C11, hw_mft_list_v0610, arraySize(hw_mft_list_v0610)},
{V6C21, hw_mft_list_v0600, arraySize(hw_mft_list_v0600)},
```

**/boards/px4/fmu-v6c/src/spi.cpp**

```C
initSPIHWVersion(V6C01, {
    initSPIBus(SPI::Bus::SPI1, {
        initSPIDevice(DRV_GYR_DEVTYPE_BMI055,  SPI::CS{GPIO::PortC, GPIO::Pin14}, SPI::DRDY{GPIO::PortE, GPIO::Pin5}),
        initSPIDevice(DRV_ACC_DEVTYPE_BMI055,  SPI::CS{GPIO::PortC, GPIO::Pin15}, SPI::DRDY{GPIO::PortE, GPIO::Pin4}),
        initSPIDevice(DRV_IMU_DEVTYPE_ICM42688P, SPI::CS{GPIO::PortC, GPIO::Pin13}, SPI::DRDY{GPIO::PortE, GPIO::Pin6}),
    }, {GPIO::PortB, GPIO::Pin2}),
    initSPIBus(SPI::Bus::SPI2, {
        initSPIDevice(SPIDEV_FLASH(0), SPI::CS{GPIO::PortD, GPIO::Pin4})
    }),
}),
initSPIHWVersion(V6C02, {         // 增加一组 V6C02 SPI 的硬件配置
    initSPIBus(SPI::Bus::SPI1, {
        initSPIDevice(DRV_GYR_DEVTYPE_BMI088,  SPI::CS{GPIO::PortC, GPIO::Pin14}, SPI::DRDY{GPIO::PortE, GPIO::Pin5}),
        initSPIDevice(DRV_ACC_DEVTYPE_BMI088,  SPI::CS{GPIO::PortC, GPIO::Pin15}, SPI::DRDY{GPIO::PortE, GPIO::Pin4}),
        initSPIDevice(DRV_IMU_DEVTYPE_ICM42688P, SPI::CS{GPIO::PortC, GPIO::Pin13}, SPI::DRDY{GPIO::PortE, GPIO::Pin6}),
    }, {GPIO::PortB, GPIO::Pin2}),
    initSPIBus(SPI::Bus::SPI2, {
        initSPIDevice(SPIDEV_FLASH(0), SPI::CS{GPIO::PortD, GPIO::Pin4})
    }),
}),
initSPIHWVersion(V6C21, {
    initSPIBus(SPI::Bus::SPI1, {
        initSPIDevice(DRV_GYR_DEVTYPE_BMI055,  SPI::CS{GPIO::PortC, GPIO::Pin14}, SPI::DRDY{GPIO::PortE, GPIO::Pin5}),
        initSPIDevice(DRV_ACC_DEVTYPE_BMI055,  SPI::CS{GPIO::PortC, GPIO::Pin15}, SPI::DRDY{GPIO::PortE, GPIO::Pin4}),
        initSPIDevice(DRV_IMU_DEVTYPE_ICM42688P, SPI::CS{GPIO::PortC, GPIO::Pin13}, SPI::DRDY{GPIO::PortE, GPIO::Pin6}),
    }, {GPIO::PortB, GPIO::Pin2}),
    initSPIBus(SPI::Bus::SPI2, {
        initSPIDevice(SPIDEV_FLASH(0), SPI::CS{GPIO::PortD, GPIO::Pin4})
    }),
}),
```

**/boards/px4/fmu-v6c/init/rc.board_sensors**

```sh
if ver hwtypecmp V6C02         # 判断 V6C02 版硬件上电启动 BMI088
then
	bmi088 -A -R 4 -s start
	bmi088 -G -R 4 -s start
else
	bmi055 -A -R 4 -s start
	bmi055 -G -R 4 -s start
fi
```

**/boards/px4/fmu-v6c/default.px4board**

```sh
CONFIG_DRIVERS_IMU_BOSCH_BMI055=y
CONFIG_DRIVERS_IMU_BOSCH_BMI088=y         # 增加将 PX4 原本就有的 BMI088 IMU 驱动编译进固件：
CONFIG_DRIVERS_IMU_INVENSENSE_ICM42688P=y
```

所有修改好的文件也已上传。

### 4. 编译PX4固件

针对自己的飞控单元选择编译指令，本工程为 **Holybro Pixhawk 6C**，指令如下：

```bash
make px4_fmu-v6c_default
```

在编译过程中，会遇到缺少一些软件包而编译失败的问题，按照编译提示逐渐安装齐软件包即可。例如本工程遇到了：

> ModuleNotFoundError: No module named 'menuconfig'
> 
> CMake Error at cmake/kconfig.cmake:6 (message):
> 
>   kconfiglib is not installed or not in PATH

> CMake Error at CMakeLists.txt:235 (project):
> 
>   The CMAKE_C_COMPILER:
> 
>   arm-none-eabi-gcc
> 
>   is not a full path and was not found in the PATH.

> Failed to import packaging: No module named 'packaging'

> Failed to import jinja2: No module named 'jinja2'

> Failed to import jsonschema: No module named 'jsonschema'

> Failed to import toml: No module named 'toml'

> ModuleNotFoundError: No module named 'future'


依次运行了以下命令进行补全：

```bash
pip3 install kconfiglib
sudo apt install gcc-arm-none-eabi
pip3 install --user packaging
pip3 install --user jinja2
pip3 install --user jsonschema
pip3 install --user toml
pip3 install future
```

## 二、安装 MAVROS

MAVROS 软件包通过 MAVLink 协议支持运算平台与飞控单元的 ROS 通信。

### 1. 安装软件包

```bash
sudo apt-get install ros-noetic-mavros ros-noetic-mavros-extras
```

### 2. 通过官方脚本安装 GeographicLib 依赖库

```bash
wget https://raw.githubusercontent.com/mavlink/mavros/master/mavros/scripts/install_geographiclib_datasets.sh
sudo -E bash ./install_geographiclib_datasets.sh
```

使用 `-E` 参数继承当前终端的环境变量，否则 sudo 不会使用代理。

## 三、安装 QGroundControl 地面站

QGC 是 PX4 飞控固件支持的地面站调试软件。

### 1. 安装依赖库

```bash
sudo usermod -a -G dialout $USER
sudo apt-get remove modemmanager -y
sudo apt install gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl -y
sudo apt install libfuse2 -y
sudo apt install libxcb-xinerama0 libxkbcommon-x11-0 libxcb-cursor-dev -y
```

### 2. 下载软件并赋予运行权限

当前官网已经不提供支持 Ubuntu 20.04.6LTS 的下载，经过验证的稳定 AppImage 已上传，并保存到 FLAG 网盘。

下载完成后，赋予软件运行权限：

```bash
chmod +x ./QGroundControl.AppImage
```

之后可以通过**双击**运行软件，或者运行`./QGroundControl.AppImage`。

> [!NOTE]
>
> 首次打开 QGC 可能飞控怎么都读不到，原因是 USB 权限还没被赋给软件，重启一下系统就可以解决。
