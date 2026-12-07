# 污染物浓度诊断工具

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

本机 `localhost` 地址仅供本机访问。要给读者一个可访问的链接，需要把 `diagnosis_app` 作为独立项目发布到 HTTPS 托管平台。推荐 Streamlit Community Cloud：将本目录（包括 `models/`、`app.py`、`core.py`、`requirements.txt`、`.streamlit/config.toml`）提交到可访问的 GitHub 仓库，然后在 Streamlit Community Cloud 中以 `app.py` 为入口创建应用。公开仓库会公开模型文件；发布前确认数据和模型共享权限。应用不包含原始训练 CSV，也不持久保存上传表。

公开链接应在实际部署成功后写入论文或制作二维码；不要把 `localhost` 地址放进论文。
