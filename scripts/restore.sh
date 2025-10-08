---
#!/bin/bash
# scripts/restore.sh
# Database restore script

set -e

if [ -z "$1" ]; then
    echo "Usage: ./restore.sh <backup_file>"
    exit 1
fi

BACKUP_FILE=$1

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Error: Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "Restoring from: $BACKUP_FILE"

# Extract backup
TEMP_DIR=$(mktemp -d)
tar -xzf $BACKUP_FILE -C $TEMP_DIR

# Restore databases
databases=("finance_auth" "finance_transactions" "finance_budgets")

for db in "${databases[@]}"; do
    SQL_FILE=$(find $TEMP_DIR -name "${db}_*.sql" | head -1)
    if [ -f "$SQL_FILE" ]; then
        echo "Restoring $db..."
        kubectl exec -i -n finance-api deployment/postgres -- \
            psql -U financeuser $db < $SQL_FILE
        echo "✓ $db restored"
    fi
done

# Cleanup
rm -rf $TEMP_DIR
echo "✓ Restore complete"