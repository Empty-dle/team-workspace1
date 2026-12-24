.PHONY: up

# 启动本地后端骨架（含依赖安装、.env 生成、本地库准备、迁移、启动服务）
up:
	./backend/scripts/dev_up.sh
