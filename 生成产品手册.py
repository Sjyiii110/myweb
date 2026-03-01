#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成「心镜产品手册.docx」Word文档
运行：python 生成产品手册.py
"""

import subprocess
import sys

def install_docx():
    """安装 python-docx"""
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx", "-q"])

try:
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.style import WD_STYLE_TYPE
except ImportError:
    print("正在安装 python-docx...")
    install_docx()
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.style import WD_STYLE_TYPE


def create_document():
    doc = Document()
    
    # ========== 封面 ==========
    title = doc.add_heading('心镜 · 心理AI智能体', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    subtitle = doc.add_paragraph('产品手册')
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].font.size = Pt(18)
    
    doc.add_paragraph()
    
    info = doc.add_paragraph('已接入千问 Plus AI大模型')
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info.runs[0].font.size = Pt(12)
    info.runs[0].font.color.rgb = RGBColor(100, 100, 100)
    
    doc.add_page_break()
    
    # ========== 目录 ==========
    doc.add_heading('目录', 1)
    toc_items = [
        '一、产品简介',
        '二、安装与启动',
        '三、功能使用指南',
        '四、常见问题',
        '五、隐私与安全',
        '六、技术支持',
        '七、版本信息',
    ]
    for item in toc_items:
        p = doc.add_paragraph(item)
        p.paragraph_format.left_indent = Inches(0.5)
    
    doc.add_page_break()
    
    # ========== 一、产品简介 ==========
    doc.add_heading('一、产品简介', 1)
    
    doc.add_heading('1.1 产品概述', 2)
    doc.add_paragraph(
        '心镜是一款基于人工智能的情绪疗愈智能体，融合了情感计算、自然语言处理与可视化技术，'
        '为用户提供温暖、专业的心理陪伴服务。'
    )
    doc.add_paragraph(
        '产品采用「深海回声」的设计理念，以海洋元素营造沉浸式的疗愈氛围，'
        '让用户在与AI的对话中感受到被倾听、被理解的温暖。'
    )
    
    doc.add_heading('1.2 核心特色', 2)
    features = [
        ('千问AI大模型', '已接入阿里云通义千问 Plus AI大模型，提供智能、共情的对话体验'),
        ('实时情绪感知', '通过对话内容分析用户情绪状态（喜悦、悲伤、愤怒、恐惧、平静）'),
        ('心象可视化', '左侧「心镜」会随对话情绪实时变化颜色、光效与粒子动画'),
        ('情绪日历', '每日对话自动记录，在日历上留下情绪表情，可回顾历史对话'),
        ('情感分析仪表板', '包含情绪雷达图、情感趋势曲线、情感词云、心象进化轨迹'),
        ('情绪便利贴', '每日小语，根据当天对话生成个性化鼓励语'),
    ]
    for name, desc in features:
        p = doc.add_paragraph()
        p.add_run(f'• {name}：').bold = True
        p.add_run(desc)
    
    doc.add_heading('1.3 适用人群', 2)
    audiences = [
        '希望记录和了解自己情绪变化的用户',
        '需要倾诉但找不到合适对象的用户',
        '对心理健康和情绪管理感兴趣的用户',
        '希望培养自我觉察能力的用户',
    ]
    for a in audiences:
        doc.add_paragraph(f'• {a}')
    
    doc.add_heading('1.4 技术架构', 2)
    tech = [
        ('后端框架', 'Python + FastAPI'),
        ('前端技术', 'Vue 3 + TypeScript + Vite'),
        ('AI模型', '阿里云通义千问 Plus (qwen-plus)'),
        ('数据存储', 'SQLite 本地数据库'),
        ('可视化', 'Chart.js + GSAP 动画'),
    ]
    for name, val in tech:
        p = doc.add_paragraph()
        p.add_run(f'• {name}：').bold = True
        p.add_run(val)
    
    doc.add_page_break()
    
    # ========== 二、安装与启动 ==========
    doc.add_heading('二、安装与启动', 1)
    
    doc.add_heading('2.1 系统要求', 2)
    requirements = [
        ('操作系统', 'Windows 10+ / macOS 10.15+ / Linux'),
        ('Python', '3.8 或更高版本'),
        ('浏览器', 'Chrome、Firefox、Safari、Edge（最新版）'),
        ('网络', '需联网以调用千问API'),
    ]
    for name, val in requirements:
        p = doc.add_paragraph()
        p.add_run(f'• {name}：').bold = True
        p.add_run(val)
    
    doc.add_heading('2.2 安装步骤', 2)
    
    doc.add_paragraph().add_run('步骤一：获取项目文件').bold = True
    doc.add_paragraph('将「心境」文件夹放置到您希望的位置（如桌面）。')
    
    doc.add_paragraph().add_run('步骤二：配置 API 密钥').bold = True
    doc.add_paragraph('1. 在「心境」文件夹中找到或创建 .env 文件')
    doc.add_paragraph('2. 添加以下内容：DASHSCOPE_API_KEY=你的阿里云API密钥')
    doc.add_paragraph('3. API 密钥获取：访问阿里云百炼平台（bailian.console.aliyun.com），在「API-KEY管理」中创建')
    
    doc.add_paragraph().add_run('步骤三：启动应用').bold = True
    doc.add_paragraph('• Windows 用户：双击 run_windows.bat')
    doc.add_paragraph('• macOS 用户：双击 run_mac.command')
    
    doc.add_heading('2.3 访问地址', 2)
    doc.add_paragraph('启动成功后，浏览器会自动打开：http://127.0.0.1:8000/')
    
    doc.add_page_break()
    
    # ========== 三、功能使用指南 ==========
    doc.add_heading('三、功能使用指南', 1)
    
    doc.add_heading('3.1 主界面布局', 2)
    doc.add_paragraph('• 左侧栏：心镜动画（情绪可视化）')
    doc.add_paragraph('• 中央区域：对话区域、情绪日历、情绪便利贴')
    doc.add_paragraph('• 右侧栏：情感分析仪表板（雷达图、趋势图、词云、心象进化）')
    
    doc.add_heading('3.2 对话功能', 2)
    doc.add_paragraph().add_run('开始对话：').bold = True
    doc.add_paragraph('在中央对话区域的输入框中输入您想说的话，按「发送」按钮或回车键发送，等待心镜回复。')
    
    doc.add_paragraph().add_run('快捷情绪标签：').bold = True
    doc.add_paragraph('输入框上方提供快捷标签（焦虑、喜悦、矛盾、平静、愤怒、悲伤、期待、疲惫），点击可快速插入。')
    
    doc.add_paragraph().add_run('导出对话：').bold = True
    doc.add_paragraph('点击「导出」按钮，可将当前对话保存为 JSON 文件。')
    
    doc.add_heading('3.3 心镜动画', 2)
    doc.add_paragraph('左侧的「心镜」是情绪的视觉化呈现：')
    states = [
        ('待机', '柔和呼吸动画，淡紫色光晕'),
        ('倾听中', '轻微收缩，月相朝向变化'),
        ('思考中', '缓慢旋转，粒子聚集'),
        ('回复中', '瞳孔微微张开，光效增强'),
        ('共鸣中', '强烈的粒子爆发，颜色随情绪变化'),
    ]
    for state, desc in states:
        p = doc.add_paragraph()
        p.add_run(f'• {state}：').bold = True
        p.add_run(desc)
    
    doc.add_paragraph()
    doc.add_paragraph().add_run('颜色含义：').bold = True
    colors = [
        ('金黄色', '喜悦'),
        ('蓝紫色', '悲伤'),
        ('橙红色', '愤怒'),
        ('灰绿色', '恐惧'),
        ('柔和紫', '平静'),
    ]
    for color, mood in colors:
        doc.add_paragraph(f'• {color} → {mood}')
    
    doc.add_heading('3.4 情绪日历', 2)
    doc.add_paragraph('• 日历显示当前月份，有对话记录的日期会显示情绪表情')
    doc.add_paragraph('• 点击「‹」「›」按钮可切换月份')
    doc.add_paragraph('• 点击有表情的日期可查看当日对话记录')
    doc.add_paragraph('• 可点击「保存当日记录」导出历史对话')
    
    doc.add_paragraph()
    doc.add_paragraph().add_run('情绪表情对照：').bold = True
    emojis = [
        ('😊', '喜悦'), ('😢', '悲伤'), ('😠', '愤怒'), ('😰', '恐惧'),
        ('😌', '平静'), ('😫', '疲惫'), ('🤔', '矛盾'), ('✨', '期待'),
    ]
    for emoji, mood in emojis:
        doc.add_paragraph(f'  {emoji} {mood}', style='List Bullet')
    
    doc.add_heading('3.5 情感分析仪表板', 2)
    dashboards = [
        ('情绪雷达图', '显示当前对话中五维情绪（喜悦、悲伤、愤怒、恐惧、平静）的分布'),
        ('情感趋势', '显示对话过程中情感效价的变化曲线，点击「查看解读」可获取AI分析'),
        ('情感词云', '从对话中提取情绪相关词汇，字号越大表示出现频率越高'),
        ('心象进化', '记录每次对话后心镜的状态快照，可查看情绪随时间的变化'),
    ]
    for name, desc in dashboards:
        p = doc.add_paragraph()
        p.add_run(f'• {name}：').bold = True
        p.add_run(desc)
    
    doc.add_heading('3.6 情绪便利贴', 2)
    doc.add_paragraph('点击「今日小语」按钮，可查看根据当天对话生成的个性化鼓励语，若当天无对话则显示随机正面小语。')
    
    doc.add_page_break()
    
    # ========== 四、常见问题 ==========
    doc.add_heading('四、常见问题', 1)
    
    faqs = [
        ('Q1：启动时提示"未找到 Python"',
         '前往 python.org 下载安装 Python 3.8+，Windows 用户安装时请勾选「Add Python to PATH」，安装后重新双击启动脚本。'),
        ('Q2：对话没有回复或报错',
         '检查 .env 文件中的 DASHSCOPE_API_KEY 是否正确配置，确保网络可以访问阿里云服务。'),
        ('Q3：端口 8000 被占用',
         '启动脚本会自动尝试其他端口。也可以在 .env 中指定：PORT=8080'),
        ('Q4：如何清空对话历史？',
         '点击页面右上角的「重新开始」按钮，可清空当前会话。'),
        ('Q5：数据保存在哪里？',
         '所有对话和日记数据保存在项目文件夹的 emotion_healer.db 文件中（SQLite数据库）。'),
    ]
    for q, a in faqs:
        p = doc.add_paragraph()
        p.add_run(q).bold = True
        doc.add_paragraph(a)
        doc.add_paragraph()
    
    doc.add_page_break()
    
    # ========== 五、隐私与安全 ==========
    doc.add_heading('五、隐私与安全', 1)
    privacy = [
        ('本地存储', '所有对话数据存储在您的本地设备上'),
        ('API传输', '对话内容会发送至阿里云千问API进行处理'),
        ('无第三方共享', '我们不会将您的数据分享给任何第三方'),
        ('可随时删除', '删除 emotion_healer.db 文件即可清除所有历史数据'),
    ]
    for name, desc in privacy:
        p = doc.add_paragraph()
        p.add_run(f'• {name}：').bold = True
        p.add_run(desc)
    
    # ========== 六、技术支持 ==========
    doc.add_heading('六、技术支持', 1)
    doc.add_paragraph('如遇问题，请检查：')
    doc.add_paragraph('1. Python 版本是否 ≥ 3.8')
    doc.add_paragraph('2. .env 文件中的 API 密钥是否正确')
    doc.add_paragraph('3. 网络是否正常连接')
    doc.add_paragraph('4. 查看启动窗口中的错误提示')
    
    # ========== 七、版本信息 ==========
    doc.add_heading('七、版本信息', 1)
    info = [
        ('产品名称', '心镜 · 心理AI智能体'),
        ('当前版本', '1.0.0'),
        ('AI模型', '通义千问 Plus (qwen-plus)'),
        ('更新日期', '2025年2月'),
    ]
    for name, val in info:
        p = doc.add_paragraph()
        p.add_run(f'• {name}：').bold = True
        p.add_run(val)
    
    doc.add_paragraph()
    doc.add_paragraph()
    closing = doc.add_paragraph('心镜 —— 愿每一次对话，都成为你内心的一面镜子')
    closing.alignment = WD_ALIGN_PARAGRAPH.CENTER
    closing.runs[0].font.italic = True
    closing.runs[0].font.color.rgb = RGBColor(100, 100, 100)
    
    return doc


if __name__ == '__main__':
    import os
    
    print('正在生成产品手册...')
    doc = create_document()
    
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '心镜产品手册.docx')
    doc.save(output_path)
    
    print(f'✓ 已生成：{output_path}')
    print()
    input('按回车键退出...')
