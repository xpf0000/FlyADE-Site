# FlyADE 官网

FlyADE 的中英双语单页官网。使用原生 HTML、CSS 和 JavaScript，可直接通过静态服务器托管。

## 本地预览

在仓库根目录运行：

```sh
python3 -m http.server 4328 --bind 127.0.0.1
```

打开 [http://127.0.0.1:4328/](http://127.0.0.1:4328/)。

## 发布和素材

GitHub Pages 从 `master` 分支的根目录发布。下载区读取 [FlyADE 的最新公开 Release](https://github.com/xpf0000/FlyADE/releases/latest)，据此匹配系统、架构和安装包格式。直接下载链接不可用时，页面会保留 GitHub Release 入口。

`assets/screens` 中是用演示项目截取的真实 FlyADE 界面，`assets/flight.webp` 是为首屏生成的背景。字体的 OFL 许可随文件存放在 `assets/fonts`。
