# 污染物浓度诊断工具

**在线访问：** <https://air-pollution-diagnosis-emergency.streamlit.app/>

本应用加载已经根据外部验证集选定的四个 XGBoost 模型：O₃/PM₂.₅ × AB/ABC。上传 Excel 表后，仅对所选模型做推断与 SHAP 解释，不执行任何重训练。首次发布前应核对 `models/manifest.json` 的模型哈希与论文所用版本一致。

## 本机启动

```powershell
cd D:\PhD\Data_Research\batch_six\diagnosis_app
D:\PhD\Anaconda3\python.exe -m streamlit run app.py
```

浏览器打开终端显示的本机地址，通常为 `http://localhost:8501`。

## 上传格式

`.xlsx` 或 `.xls`。必须有 `时间` 列及页面列出的所选模型特征列；额外列允许存在。时间列必须为 Excel 日期时间或可解析的日期时间文本。特征需为有限数值，不允许缺失。若有与所选污染物同名的实测列，页面计算 MAE、RMSE、MBE；至少两条实测值不同的样本才计算 R²。无实测列时仍提供预测结果。单样本显示预测值与结果表；多样本增加时序图和 SHAP 蜂窝图。

上传表特征的定义、单位和时间尺度需与训练数据一致。应用不会自动换算单位，也不将同期诊断结果解释为未来浓度预报。

## 公开链接部署

本机 `localhost` 地址仅供本机访问。本应用已推送到公开仓库：

<https://github.com/programming-xy/air-pollution-diagnosis>

在 <https://share.streamlit.io/> 使用 `programming-xy` GitHub 账号登录，选择 **Create app / New app → Deploy a public app from GitHub**，填写：

- Repository：`programming-xy/air-pollution-diagnosis`
- Branch：`main`
- Main file path：`app.py`

确认后点击 **Deploy**，等待依赖安装和应用启动。打开生成的 `*.streamlit.app` 地址，上传一份测试 Excel，并检查模型选择、预测和 SHAP 图，再将该实际地址写入论文或制作二维码。应用不包含原始训练 CSV，也不持久保存上传表；公开仓库包含四个模型文件。

公开链接应在实际部署成功后写入论文或制作二维码；不要把 `localhost` 地址放进论文。
