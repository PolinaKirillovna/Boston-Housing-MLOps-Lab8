# OpenFoodFacts Clustering — ЛР8: миграция на Kubernetes

Контур из ЛР7 (источник Cassandra + витрина на Scala + модель на PySpark)
перенесён в Kubernetes. Используется одноузловой кластер из Docker Desktop:
поды берут локально собранные образы (без registry). Согласно заданию допускается
упрощение инфраструктуры — Spark-задания выполняются в local-режиме внутри подов
(`spark-submit --master local[2]` в образе витрины, локальный PySpark в образе
модели), а оркестрацию, очерёдность, накат и утилизацию ресурсов обеспечивает k8s.

## Состав
```
k8s/
  00-namespace.yaml      namespace openfoodfacts
  10-cassandra.yaml      источник: StatefulSet cassandra (PVC) + headless-сервис
  20-init.yaml           ConfigMap со схемой + Job, накатывающий init.cql
  30-seed.yaml           Job: initContainer качает данные -> seed грузит products
  40-mart-prepare.yaml   Job: витрина prepare (products -> product_features)
  50-model.yaml          Job: модель (product_features -> model_predictions)
  60-mart-publish.yaml   Job: витрина publish (model_predictions -> product_clusters)
scripts/
  deploy.sh              поэтапный запуск с ожиданием каждого этапа
  teardown.sh            удаление namespace со всеми ресурсами
model/                   дистрибутив модели (PySpark) — для zip-архива сдачи
mart/                    витрина (Scala/Spark)
db/init.cql             схема (та же, что в ConfigMap)
```

## Предварительно
1. Docker Desktop → Settings → Kubernetes → **Enable Kubernetes** (дождаться
   статуса running). Проверка: `kubectl config use-context docker-desktop`.
2. `kubectl` установлен (идёт с Docker Desktop).
3. VPN **выключен** (нужны загрузка образов и скачивание данных в seed-поде).

## Образы
Поды используют образы `off-model:lab8` и `off-mart:lab8` локально
(`imagePullPolicy: IfNotPresent`). Самый быстрый путь — переметить образы ЛР7
(пересборка не нужна, код тот же):
```
docker tag off-model:lab7 off-model:lab8
docker tag off-mart:lab7 off-mart:lab8
```
Если образов ЛР7 нет — собрать из этого репозитория:
```
docker build -t off-model:lab8 ./model
docker build -t off-mart:lab8 ./mart
```

## Запуск
```
./scripts/deploy.sh
```
Скрипт поэтапно (пункты 2-4 ЛР8) поднимает источник, накатывает схему, сидирует
данные, затем запускает витрину `prepare` → модель → витрину `publish`, ожидая
успешного завершения каждого шага. В конце печатает число строк в
`product_clusters`.

Ручной режим — те же манифесты по очереди:
```
kubectl apply -f k8s/00-namespace.yaml
kubectl apply -f k8s/10-cassandra.yaml
kubectl -n openfoodfacts rollout status statefulset/cassandra
kubectl apply -f k8s/20-init.yaml
kubectl -n openfoodfacts wait --for=condition=complete job/cassandra-init
kubectl apply -f k8s/30-seed.yaml
kubectl -n openfoodfacts wait --for=condition=complete job/seed
kubectl apply -f k8s/40-mart-prepare.yaml
kubectl -n openfoodfacts wait --for=condition=complete job/mart-prepare
kubectl apply -f k8s/50-model.yaml
kubectl -n openfoodfacts wait --for=condition=complete job/model
kubectl apply -f k8s/60-mart-publish.yaml
kubectl -n openfoodfacts wait --for=condition=complete job/mart-publish
```

## Проверка работоспособности
```
kubectl -n openfoodfacts get pods
kubectl -n openfoodfacts logs job/mart-prepare
kubectl -n openfoodfacts logs job/model
kubectl -n openfoodfacts logs job/mart-publish
kubectl -n openfoodfacts exec cassandra-0 -- cqlsh -e "SELECT count(*) FROM openfoodfacts.product_clusters;"
```
Ожидается ~3386 строк в `product_clusters` (как в ЛР7).

## Накат обновлений (пункты 2-4)
Поэтапный запуск выше и есть постепенная сборка контура: сначала источник и
модель, затем витрина, затем повторный прогон модели. Обновить сервис на новую
версию образа:
```
docker build -t off-model:lab8 ./model        # новая версия
kubectl -n openfoodfacts delete job/model
kubectl -n openfoodfacts apply -f k8s/50-model.yaml
```
Для постоянно работающих сервисов k8s выполняет rolling update через Deployment
(`kubectl set image ... && kubectl rollout status`); здесь вычисления —
пакетные Job'ы, поэтому обновление = повторный деплой нового образа.

## Утилизация ресурсов (70–80 %)
У всех подов заданы `requests`/`limits`. `requests` выставлены близко к реальному
потреблению (~70 % от лимита): Cassandra heap 1024M при лимите 1536Mi (~67 %),
Spark-задания — `requests` 1Gi/500m при лимитах 1536Mi/1500m. Это убирает
переподписку и держит фактическую утилизацию в районе 70–80 %. Текущие значения
видны через `kubectl -n openfoodfacts top pods` (нужен metrics-server) либо в
Docker Desktop. Инфраструктура упрощена до одного узла и local-режима Spark.

## Репликация
Источник развёрнут как StatefulSet с PVC и headless-сервисом — это база для
репликации (масштабируется `replicas` + согласованный `replication_factor`
keyspace). На одном узле Docker Desktop держим `replicas: 1` и RF=1; на кластере
из нескольких узлов значения поднимаются совместно.

## Очистка
```
./scripts/teardown.sh
```

## Допустимые альтернативы (по заданию)
Сборка в Helm chart, OpenShift, секреты в k8s Secrets — разрешены. Здесь выбран
минимальный путь на чистых манифестах + Docker Desktop Kubernetes как наиболее
воспроизводимый.
