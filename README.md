# Belmo 演示小站

一个 Flask 留言板，用来演示 Belmo 免费档部署。打开页面就能看到：
留言发布/删除、累计访问次数、留言条数、内存占用、服务器时间。

## 文件

- `app.py`：全部代码，一个文件。留言存在 SQLite（`data/guestbook.db`），
  `/health` 供平台健康检查用，必须返回 200。
- `requirements.txt`：只依赖 Flask。

## 在 Belmo 上部署

1. Belmo 控制台新建 Web Service，选这个仓库。
2. Language 选 Python，Start Command 填 `python app.py`。
3. 部署完成拿到 `xxx.belmo.io` 地址，打开就能用。

## 注意

- Belmo 免费档 1 个服务、0.5 vCPU/512MB，24/7 常开、不休眠。
- 免费档没有持久化说明，留言数据只适合演示，别当正式数据库用。
