"""Short Chinese diagnostics; preserve protocol codes separately in records."""
import re

STAGES = dict(before="前测", training="训练", checkpoint="轮后读出", after="后测",
              excitation="激励", scan="扫描", combination="组合", manual="换阻", wait="静置")
OPERATIONS = dict(idle="准备", off_guard="关断检查", lower_settle="回流检查", power_settle="电压建立",
                  settling="接通检查", pulse="采样", rest="休息", ramp_down="关闭激励", open_routes="断开电极")
REASONS = {
    "none": "无故障", "not_integrated": "固件不匹配，请更新固件",
    "not_ready": "主控未就绪，请重新连接", "config": "参数未通过检查，请校验计划",
    "busy": "主控忙，请先停止当前实验", "route": "电极开关检查失败，请检查接线",
    "voltage": "激励电压异常，请检查供电与负载", "transport": "采样芯片通信失败，请检查连接",
    "crc": "数据校验失败，请检查USB与接线", "sequence": "采样不连续，请降低采样速度",
    "timestamp": "采样时间异常，请重新连接", "saturation": "采样超量程，请减小电压或负载",
    "overcurrent": "电流超过保护值，请减小电压或负载",
    "sample_overflow": "采样缓存已满，请降低采样速度",
    "event_overflow": "状态缓存已满，请降低采样速度",
    "drdy_timeout": "采样芯片无应答，请检查连接", "host_timeout": "电脑连接超时，请重新连接",
    "resync": "采样芯片已复位，请重新连接", "aborted": "实验已取消",
    "settings_storage": "设置保存失败，请重新应用",
}


def location(action=None, last_step=0):
    if not action:
        return "开始检查"
    if action.get("kind") in ("manual", "wait"):
        return f"第{last_step}步后·{STAGES[action['kind']]}"
    stage = STAGES.get(action.get("stage"), "检查")
    name = action.get("name", "")
    cycle = f"·第{action['cycle']}轮" if action.get("cycle") else ""
    return f"第{action.get('index', last_step)}步·{stage} {name}{cycle}".strip()


def fault_message(reason, device, event=None):
    if reason != "overcurrent":
        return REASONS.get(reason, "主控异常，请检查设备后重连")
    limit = device.get("current_limit_ma")
    channel = (event or {}).get("arg0", 0)
    if device.get("current_limit_scope") == "channel" and 1 <= channel <= 5:
        ma = event["arg1"] * 375 / 131072
        return f"T{channel + 14:02d}过流（{ma:.1f}>{limit}mA），请减小电压或负载"
    scope = "单通道" if device.get("current_limit_scope") == "channel" else "总电流"
    return f"{scope}超过{limit}mA，请减小电压或负载" if limit is not None else REASONS[reason]


def failure_detail(message, action=None, last_step=0, routes_off=False, operation=None):
    # Unknown driver exceptions are kept in the technical log, not shown raw.
    if not re.search(r"[\u3400-\u9fff]", message):
        message = "连接或记录异常，请检查USB与保存目录"
    message = message[:120]
    where = location(action, last_step) + (f"·{operation}" if operation else "")
    return f"{where}：{message}。" + ("已确认关断。" if routes_off else "关断未确认，请检查设备。")
