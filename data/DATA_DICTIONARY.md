# 数据字典

CSV 文件统一使用 UTF-8 with BOM，便于 Excel 直接打开。时间字段保存为带时区 ISO 8601 字符串，系统内部使用 pandas 带时区 datetime。

## 通用字段

| 字段 | 中文含义 | 单位/格式 | 来源 | 缺失情况 |
| --- | --- | --- | --- | --- |
| `city_slug` | 城市稳定标识 | 文本 | 项目配置 | 不应缺失 |
| `city_name` | 城市中文名 | 文本 | 项目配置 | 不应缺失 |
| `timezone` | IANA 时区 | 如 `Asia/Shanghai` | 项目配置/API | 不应缺失 |
| `source` | 数据供应方 | 文本 | API 元数据 | 不应缺失 |
| `data_mode` | 数据模式 | live/cache/snapshot | 数据服务 | 不应缺失 |
| `captured_at` | 数据采集时间 | ISO 8601 UTC | 采集程序 | 不应缺失 |

## `current.csv`

| 字段 | 中文含义 | 单位 |
| --- | --- | --- |
| `time` | 当前天气时间 | 带时区日期时间 |
| `temperature_c` | 2 米气温 | °C |
| `apparent_temperature_c` | 体感温度 | °C |
| `relative_humidity_pct` | 相对湿度 | % |
| `precipitation_mm` | 总降水 | mm |
| `rain_mm` | 降雨量 | mm |
| `showers_mm` | 阵雨量 | mm |
| `snowfall_cm` | 降雪量 | cm |
| `weather_code` | WMO 天气代码 | 整数 |
| `weather_condition` | 天气代码中文说明 | 文本 |
| `cloud_cover_pct` | 云量 | % |
| `pressure_hpa` | 海平面气压 | hPa |
| `wind_speed_kmh` | 10 米风速 | km/h |
| `wind_direction_deg` | 风向 | ° |
| `wind_gusts_kmh` | 阵风速度 | km/h |
| `is_day` | 是否日间 | 1/0 |

## `hourly.csv`

除当前天气字段外，增加 `precipitation_probability_pct` 和 `uv_index`。每行代表一个本地小时。若供应方没有返回概率或紫外线值，字段保留为空值，不按 0 处理。

## `daily.csv`

| 字段 | 中文含义 | 单位 |
| --- | --- | --- |
| `date` | 本地日期 | 带时区零点 |
| `weather_code` | WMO 天气代码 | 整数 |
| `temp_max_c` / `temp_min_c` | 日最高/最低温度 | °C |
| `apparent_max_c` / `apparent_min_c` | 日最高/最低体感温度 | °C |
| `sunrise` / `sunset` | 日出/日落 | 带时区日期时间 |
| `daylight_duration_s` | 日照时长 | 秒 |
| `sunshine_duration_s` | 实测日照时长 | 秒 |
| `uv_index_max` | 日最大紫外线指数 | 无量纲 |
| `precip_sum_mm` | 日总降水 | mm |
| `rain_sum_mm` | 日降雨量 | mm |
| `showers_sum_mm` | 日阵雨量 | mm |
| `snowfall_sum_cm` | 日降雪量 | cm |
| `precip_hours` | 有降水小时数 | 小时 |
| `precip_prob_max_pct` | 日最大降水概率 | % |
| `wind_max_kmh` | 日最大风速 | km/h |
| `wind_gust_max_kmh` | 日最大阵风 | km/h |
| `wind_direction_dominant_deg` | 主导风向 | ° |

## `air_quality_current.csv` 与 `air_quality_hourly.csv`

包含 `us_aqi`、`pm10_ug_m3`、`pm2_5_ug_m3`、二氧化碳、二氧化氮、二氧化硫、臭氧、紫外线和六类花粉字段。单位按字段后缀解释。花粉字段在部分城市或地区可能为空。

## `history.csv`

历史日数据包含 `temp_mean_c`、`apparent_mean_c`、`humidity_mean_pct`、降水、风、紫外线、辐射和 ET0 等字段，供趋势分析和 KMeans 聚类使用。

## 质量报告

每座城市的 `quality.json` 记录：

- 输出行数。
- 删除的重复时间记录数。
- 因超出合理范围而置空的值及数量。
- 各字段空值数量。

范围校验用于排除明显损坏的数值，例如负降水、湿度超过 100%、雷暴天气出现 400 km/h 的普通风速。置空不会伪造填补值。

