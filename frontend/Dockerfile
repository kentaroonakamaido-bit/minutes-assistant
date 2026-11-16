# 画面のイメージ。Node でビルドした静的ファイルを、nginx に入れて返す（compose の web、本番の ECS の web）

# ビルドは、作業している PC と同じ種類の CPU で行う（できるファイルは、どの CPU でも同じ）
FROM --platform=$BUILDPLATFORM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.28-alpine
# /etc/nginx/templates/ のファイルは、起動時に ${API_UPSTREAM} を置き換えて conf.d/ に置かれる
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
ENV API_UPSTREAM=api:8000
