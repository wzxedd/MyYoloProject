# RDK X5 密封圈分拣脱机运行说明

本方案用于让 RDK X5 板端在不连接 RDK Studio、不依赖电脑命令的情况下自动运行密封圈分拣系统。

## 功能

- 开机自动启动 8090 网页服务。
- 自动打开 MIPI cam2 摄像头。
- 自动加载 RDK X5 BPU `.bin` 模型。
- 根据模型类别输出分拣通道。
- 页面显示分拣总数、A/B/C 通道计数和当前分拣结果。
- 可选 TCP 输出分拣结果给外部控制设备。

## 安装开机自启动

在 RDK X5 板端执行：

```bash
cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject
sudo bash scripts/rdk/install_offline_service.sh
```

安装后会生成：

```text
/etc/systemd/system/rdk-seal-sorting.service
/etc/rdk_seal_sorting.env
```

## 访问网页

```text
http://板端IP:8090/
```

常用地址：

```text
http://192.168.128.10:8090/
http://192.168.1.58:8090/
```

## 管理命令

查看状态：

```bash
systemctl status rdk-seal-sorting --no-pager
```

查看日志：

```bash
journalctl -u rdk-seal-sorting -f
```

重启服务：

```bash
sudo systemctl restart rdk-seal-sorting
```

停止服务：

```bash
sudo systemctl stop rdk-seal-sorting
```

取消开机自启动：

```bash
cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject
sudo bash scripts/rdk/uninstall_offline_service.sh
```

## 配置文件

脱机配置文件：

```bash
sudo nano /etc/rdk_seal_sorting.env
```

关键参数：

```text
PORT=8090
MODEL=dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin
BACKEND=bpu
CLASSES=dist/rdkx5_deploy/config/custom.list

MIPI_PIPE_ID=1
MIPI_CHANNEL=2
MIPI_SENSOR_WIDTH=1920
MIPI_SENSOR_HEIGHT=1080
MIPI_WIDTH=640
MIPI_HEIGHT=480

CONF=0.01
MAX_TARGETS=1
SORT_DEBOUNCE=0.8
```

如果要启用 TCP 输出给外部控制设备：

```text
TCP_ENABLE=1
TCP_HOST=外部设备IP
TCP_PORT=6000
```

修改后重启：

```bash
sudo systemctl restart rdk-seal-sorting
```

## 分拣通道

当前类别文件：

```text
semi-finished product
brown
black
```

默认分拣规则：

```text
class 0 -> A 通道 -> 半成品
class 1 -> B 通道 -> 棕色
class 2 -> C 通道 -> 黑色
其他    -> NG 通道
```

接口输出示例：

```json
{
  "type": "seal_sorting_result",
  "sort": {
    "route": "A",
    "action": "semi_finished",
    "label": "半成品",
    "class_id": 0,
    "class_name": "semi-finished product",
    "score": 0.4863
  },
  "targets": []
}
```
