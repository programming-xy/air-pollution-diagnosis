# 污染物浓度诊断工具

**中文入口：** <https://air-pollution-diagnosis-emergency.streamlit.app/>

**English interface:** <https://air-pollution-diagnosis-emergency.streamlit.app/?lang=en>

本应用加载已经根据外部验证集选定的四个 XGBoost 模型：O₃/PM₂.₅ × AB/ABC。上传 Excel 表后，仅对所选模型做推断与 SHAP 解释，不执行任何重训练。首次发布前应核对 `models/manifest.json` 的模型哈希与论文所用版本一致。

## 本机启动

```powershell
cd D:\PhD\Data_Research\batch_six\diagnosis_app
D:\PhD\Anaconda3\python.exe -m streamlit run app.py
```

浏览器打开终端显示的本机地址，通常为 `http://localhost:8501`。

## 上传格式

`.xlsx` 或 `.xls`。中文版可使用 `时间`，英文版可使用 `Time`；两种界面均接受原始特征列名，英文版还接受页面模板中的英文特征列名。额外列允许存在。时间列必须为 Excel 日期时间或可解析的日期时间文本。特征需为有限数值，不允许缺失。若有与所选污染物同名的实测列，页面计算 MAE、RMSE、MBE；至少两条实测值不同的样本才计算 R²。无实测列时仍提供预测结果。单样本显示预测值与结果表；多样本增加时序图和 SHAP 蜂窝图。

上传表特征的定义、单位和时间尺度需与训练数据一致。应用不会自动换算单位，也不将同期诊断结果解释为未来浓度预报。

## 论文二维码

- [英文入口 SVG 矢量二维码](qr_codes/air_pollution_diagnosis_en.svg) · [PNG](qr_codes/air_pollution_diagnosis_en.png)
- [中文入口 SVG 矢量二维码](qr_codes/air_pollution_diagnosis_zh.svg) · [PNG](qr_codes/air_pollution_diagnosis_zh.png)
- [英文入口 AQ 标识版 SVG](qr_codes/air_pollution_diagnosis_en_branded.svg) · [PNG](qr_codes/air_pollution_diagnosis_en_branded.png)
- [中文入口 AQ 标识版 SVG](qr_codes/air_pollution_diagnosis_zh_branded.svg) · [PNG](qr_codes/air_pollution_diagnosis_zh_branded.png)

SCI 论文建议使用英文入口的 SVG，排版时在二维码下方标注完整 URL。二维码保留白色边距，不裁剪边框。AQ 标识版是可选的设计稿；英文和中文 PNG 均已在 200–848 像素宽度下解码核对链接。

如需在应用地址变化后重制：先运行 `python -m pip install "qrcode[pil]"`，修改 `make_qr_codes.py` 中的 `LINKS`，再运行 `python make_qr_codes.py` 和 `python make_branded_qr.py`。这一步只更新论文图片，不影响在线应用的运行依赖。

## English overview

This bilingual web app provides concurrent O₃ and PM₂.₅ concentration diagnosis using four frozen XGBoost models (AB and ABC for each pollutant). Upload an Excel workbook with **Time** and the selected model's required features. Additional columns are ignored. Predictions are provided for every sample; a time-series plot and SHAP summary plot are shown for multiple samples. If observed concentrations are supplied, the app reports MAE, RMSE, and R² where defined. The app does not fit or update models from uploaded data. Download the model-specific English template from the web interface.

## 公开链接部署

本机 `localhost` 地址仅供本机访问。本应用已推送到公开仓库：

<https://github.com/programming-xy/air-pollution-diagnosis>

在 <https://share.streamlit.io/> 使用 `programming-xy` GitHub 账号登录，选择 **Create app / New app → Deploy a public app from GitHub**，填写：

- Repository：`programming-xy/air-pollution-diagnosis`
- Branch：`main`
- Main file path：`app.py`

确认后点击 **Deploy**，等待依赖安装和应用启动。应用不包含原始训练 CSV，也不持久保存上传表；公开仓库包含四个模型文件。

论文中使用上方的实际线上地址；不要把 `localhost` 地址放进论文。
