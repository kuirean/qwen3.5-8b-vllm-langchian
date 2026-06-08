"""
系统时间工具 —— 获取当前日期和时间
"""
import datetime
from langchain.tools import tool


@tool
def get_current_datetime() -> str:
    """
    获取当前系统日期和时间。当用户问"今天""最近""现在"等时间相关问题时，必须先调用此工具。
    返回: 当前日期、时间、星期
    """
    now = datetime.datetime.now()
    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    wd = weekdays[now.weekday()]
    return f"当前时间: {now.strftime('%Y年%m月%d日 %H:%M:%S')} {wd}"


datetime_tool = get_current_datetime
