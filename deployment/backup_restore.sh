#!/bin/sh
# AIOS Database Backup & S3 upload automation script (v2.0)

BACKUP_DIR="/tmp/aios_backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/aios_db_backup_${TIMESTAMP}.tar.gz"

echo "Starting AIOS SQLite database backup..."
mkdir -p "${BACKUP_DIR}"

# Compress database files
tar -czf "${BACKUP_FILE}" auth.db memory.db

if [ -f "${BACKUP_FILE}" ]; then
    echo "Backup file created: ${BACKUP_FILE}"
    
    # Check if python AWS S3 loader client exists to execute upload
    if command -v python >/dev/null 2>&1; then
        echo "Uploading backup onto simulated S3 bucket..."
        python -c "
import sys
sys.path.insert(0, '.')
from integrations.aws_infrastructure import aws_client
res = aws_client.upload_backup_to_s3('${BACKUP_FILE}', 'aios-db-production-backups')
print('Upload status:', res['status'])
"
    else
        echo "Python not available to execute S3 upload task."
    fi
else
    echo "Backup compression failed."
    exit 1
fi

echo "AIOS backup sequence completed."
