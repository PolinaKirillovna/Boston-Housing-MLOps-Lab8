#!/usr/bin/env bash
# Полная очистка: удаляет namespace со всеми ресурсами и PVC.
set -euo pipefail
kubectl delete namespace openfoodfacts --ignore-not-found
