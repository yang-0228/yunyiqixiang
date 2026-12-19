# 云衣气象 WeatherWear 期末课程设计

当前交付版本：WeatherWear 1.0.0。

本项目面向学生、通勤人员、户外活动者和儿童老人照护者，将 Open-Meteo 天气数据、
体感与舒适度计算、可解释穿衣推荐、数字衣橱、城市比较、旅行规划、KMeans 天气洞察
和导出功能整合为一个本地 Flask 应用。

技术栈：Python 3.11+、Flask、SQLAlchemy/SQLite、pandas、NumPy、scikit-learn、
Plotly、openpyxl、ReportLab、APScheduler 和 pytest。

## 团队信息

- 第4组，大二统计，教学班号 STAT2505.01
- 组长：李天语，10255000408
- 组员：朱奕菲，10255000405；陶璨，10255000401；杨昕玥，10255000462

## 目录

```text
WeatherWear_期末课程设计/
├─ source/             完整源码、测试和运行入口
├─ data/               原始响应、快照、处理后 CSV、分析结果和数据字典
├─ assets/             架构图、流程图、图标和展示素材
├─ docs/               实验报告、测试报告、架构说明和使用说明
├─ presentation/       12 分钟答辩 PPT
├─ README.md
├─ requirements.txt
├─ requirements-test.txt
├─ start.bat
├─ start_offline.bat
└─ run_tests.bat
```

答辩逐字稿单独保存，不在本提交包内。

## 首次启动

1. 确认已安装 Python 3.11 或更高版本。
2. 双击 `start.bat`。
3. 首次运行会创建 `.venv`、安装依赖、初始化数据库和演示服饰。
4. 浏览器访问 `http://127.0.0.1:5000`。

断网演示双击 `start_offline.bat`。系统会读取 `data/snapshots` 和 `data/processed`，
页面明确显示“离线快照”，不会把快照标成实时数据。

## 测试

双击 `run_tests.bat`。测试使用本地快照和临时数据库，不依赖联网。

主要验收结果：

- 62 项自动化测试通过。
- 源码覆盖率 86%。
- 浏览器主流程控制台错误 0。
- 1440、1024 和 390 三档视口无横向溢出。
- 25 项代表性颜色对比检查全部通过。

## 文档

- 实验报告：`docs/云衣气象_期末课程设计实验报告.docx`
- 测试报告：`docs/STAGE8_TEST_REPORT.md`
- 使用说明：`docs/使用说明.md`
- 系统架构：`docs/ARCHITECTURE.md`
- 算法设计：`docs/ALGORITHM_DESIGN.md`
- 数据字典：`data/DATA_DICTIONARY.md`

## 数据与安全边界

- Open-Meteo 返回的是模型天气数据，不等同于气象站实时观测。
- 离线快照只用于演示，采集时间以页面和快照元数据为准。
- 穿衣建议用于生活辅助，不替代医疗、职业健康或灾害安全建议。
- 系统风险提示由项目阈值生成，不代表官方气象预警。
- 当前为本地单用户 Flask + SQLite 应用，未验证多用户并发和云端部署。
