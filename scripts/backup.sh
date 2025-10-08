#!/bin/bash
# scripts/backup.sh
# Database backup script

set -e

BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup PostgreSQL databases
echo "Backing up databases..."

databases=("finance_auth" "finance_transactions" "finance_budgets")

for db in "${databases[@]}"; do
    echo "Backing up $db..."
    kubectl exec -n finance-api deployment/postgres -- \
        pg_dump -U financeuser $db > ${BACKUP_DIR}/${db}_${DATE}.sql
    echo "✓ $db backed up"
done

# Compress backups
echo "Compressing backups..."
tar -czf ${BACKUP_DIR}/finance_api_backup_${DATE}.tar.gz ${BACKUP_DIR}/*_${DATE}.sql
rm ${BACKUP_DIR}/*_${DATE}.sql
echo "✓ Backups compressed"

# Keep only last 7 days of backups
find $BACKUP_DIR -name "finance_api_backup_*.tar.gz" -mtime +7 -delete
echo "✓ Old backups cleaned"

echo "Backup complete: finance_api_backup_${DATE}.tar.gz"