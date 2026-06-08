#!/usr/bin/env bash
# Поэтапный запуск контура в Kubernetes (пункты 2-4 ЛР8): источник -> схема ->
# сидирование -> витрина prepare -> модель -> витрина publish. Между этапами
# ждём успешного завершения предыдущего.
set -euo pipefail

NS=openfoodfacts
K8S="$(cd "$(dirname "$0")/../k8s" && pwd)"

kubectl apply -f "$K8S/00-namespace.yaml"

echo "==> Источник: Cassandra"
kubectl apply -f "$K8S/10-cassandra.yaml"
kubectl -n "$NS" rollout status statefulset/cassandra --timeout=360s

echo "==> Схема (единый формат хранения)"
kubectl apply -f "$K8S/20-init.yaml"
kubectl -n "$NS" wait --for=condition=complete job/cassandra-init --timeout=300s

echo "==> Сидирование источника"
kubectl apply -f "$K8S/30-seed.yaml"
kubectl -n "$NS" wait --for=condition=complete job/seed --timeout=900s

echo "==> Витрина: prepare (предобработка -> product_features)"
kubectl apply -f "$K8S/40-mart-prepare.yaml"
kubectl -n "$NS" wait --for=condition=complete job/mart-prepare --timeout=900s

echo "==> Модель: k-means (product_features -> model_predictions)"
kubectl apply -f "$K8S/50-model.yaml"
kubectl -n "$NS" wait --for=condition=complete job/model --timeout=900s

echo "==> Витрина: publish (model_predictions -> product_clusters)"
kubectl apply -f "$K8S/60-mart-publish.yaml"
kubectl -n "$NS" wait --for=condition=complete job/mart-publish --timeout=900s

echo "==> Готово. Проверка результата:"
kubectl -n "$NS" exec cassandra-0 -- cqlsh -e \
  "SELECT count(*) FROM openfoodfacts.product_clusters;"
