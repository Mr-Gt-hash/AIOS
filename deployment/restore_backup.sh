#!/bin/sh
# AIOS Database Restoration recovery script (v2.0)

if [ -z "$1" ]; then
    echo "Usage: $0 <path_to_backup_file.tar.gz>"
    exit 1
fi

BACKUP_FILE="$1"

if [ ! -f "${BACKUP_FILE}" ]; then
    echo "Error: Backup file not found: ${BACKUP_FILE}"
    exit 1
fi

echo "Warning: This will overwrite active database files auth.db and memory.db."
echo "Restoring databases from backup..."

# Extract compressed files
tar -xzf "${BACKUP_FILE}"

echo "Database restoration sequence completed successfully."
