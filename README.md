# 修复DAPlink在Ubuntu权限问题



## 前言

今天我尝试在我的Ubuntu24.04.03安装的Clion使用openocd通过连接开发版上的DAPLink烧录程序，一直遇到报错，具体代码为

```
/usr/local/bin/openocd -s /usr/local/share/openocd/scripts -f /home/pzmpdm/STM32_Project/daplink.cfg -c "tcl_port disabled" -c "gdb_port disabled" -c "tcl_port disabled" -c "program \"/home/pzmpdm/STM32_Project/firstLinux/build/Debug/firstLinux.elf\"" -c reset -c shutdown
Open On-Chip Debugger 0.12.0+dev-01312-gaa9ff8dc5 (2025-12-05-16:38)
Licensed under GNU GPL v2
For bug reports, read
	http://openocd.org/doc/doxygen/bugs.html
adapter speed: 1000 kHz
DEPRECATED! use 'tcl port' not 'tcl_port'
DEPRECATED! use 'gdb port', not 'gdb_port'
DEPRECATED! use 'tcl port' not 'tcl_port'
Error: unable to open CMSIS-DAP device 0xd28:0x204
Error: unable to find a matching CMSIS-DAP device
** OpenOCD init failed **
shutdown command invoked
embedded:startup.tcl:1949: Error: 
in procedure 'program' 
in procedure 'program_error' called at file "embedded:startup.tcl", line 1984
at file "embedded:startup.tcl", line 1949
```

并且在终端输入以下指令显示可以正常连接

```
sudo openocd -f <your daplink.cfg path>
```

在询问deepseek和chatGPT后，都告诉我这是因为权限问题，它们的解决方法都是添加udev规则，将usb中的VID:0d28 PID:0204权限改为0666，具体规则如下

```
SUBSYSTEM=="usb", ATTR{idVendor}=="0d28", ATTR{idProduct}=="0204", MODE="0666"
```

编者尝试后**无法解决**，继续追问chatGPT，得到以下解决方法



## 解决方案

### 1.创建规则文件

```
sudo vim /etc/udev/rules.d/60-daplink.rules
```

### 2.添加以下三行

```
KERNEL=="hidraw*", SUBSYSTEM=="hidraw", ATTRS{idVendor}=="0d28", MODE="0666"
KERNEL=="hidraw*", SUBSYSTEM=="hidraw", ATTRS{idVendor}=="0d28", ATTRS{idProduct}=="0204", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="0d28", MODE="0666"
```

### 3.保存，然后在终端执行

```
sudo udevadm control --reload-rules
sudo udevadm trigger
```

### 4.拔插DAPLink，执行

```
ls -l /dev/hidraw*
```

这时应该看到：

```
crw-rw-rw- 1 root root ...
```

此时权限问题**立即消失**

并且在Clion中可以正常烧录程序



## 结语

ARM公司在设计DAPlink时为了使其能够 **“即插即用”** ，无需安装对应驱动，所以 CMSIS-DAP 协议是基于 **HID** 作为调试接口，而 HID 设备大多为鼠标、键盘，出于安全原因Linux默认严格限制访问，就出现了以上问题。而ST-Link走的是 **USB** 协议，有ST公司专门提供的USB描述符，Ubuntu内置的udev规则自动允许普通用户访问。**祝你不用再sudo openocd!**


