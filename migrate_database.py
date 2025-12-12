# migrate_database.py
"""
Migration script to upgrade from old database schema to new schema.
Run this if you have an existing bot.db from the original version.

Usage: python migrate_database.py
"""

import sqlite3
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def backup_database(db_path: str = "bot.db"):
    """Create a backup of the existing database."""
    import shutil
    from datetime import datetime
    
    backup_path = f"bot_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    try:
        shutil.copy2(db_path, backup_path)
        logger.info(f"✅ Backup created: {backup_path}")
        return True
    except Exception as e:
        logger.error(f"❌ Backup failed: {e}")
        return False


def check_table_exists(cursor, table_name: str) -> bool:
    """Check if a table exists."""
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    )
    return cursor.fetchone() is not None


def migrate_subscriptions(cursor):
    """Migrate subscriptions table to new schema."""
    logger.info("Migrating subscriptions table...")
    
    if not check_table_exists(cursor, 'subscription'):
        logger.warning("Old subscription table not found, skipping")
        return
    
    # Check if new table exists
    if check_table_exists(cursor, 'subscriptions'):
        logger.info("New subscriptions table already exists")
        
        # Copy data from old to new if new is empty
        cursor.execute("SELECT COUNT(*) FROM subscriptions")
        if cursor.fetchone()[0] == 0:
            logger.info("Copying data from old table...")
            cursor.execute("""
                INSERT INTO subscriptions 
                    (id, user_id, locations, categories, min_price, max_price, 
                     min_roi, min_cashflow, created_at, is_active)
                SELECT 
                    id, user_id, locations, categories, min_price, max_price,
                    min_roi, min_cashflow, 
                    datetime('now'), 1
                FROM subscription
            """)
            logger.info(f"✅ Copied {cursor.rowcount} subscriptions")
        return
    
    # Rename old table
    cursor.execute("ALTER TABLE subscription RENAME TO subscription_old")
    
    # Create new table with proper schema
    cursor.execute("""
        CREATE TABLE subscriptions (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            locations VARCHAR(1000) NOT NULL,
            categories VARCHAR(500) NOT NULL,
            min_price INTEGER NOT NULL,
            max_price INTEGER NOT NULL,
            min_roi FLOAT NOT NULL,
            min_cashflow FLOAT NOT NULL,
            created_at TIMESTAMP NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT 1
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX idx_user_id ON subscriptions(user_id)")
    
    # Copy data
    cursor.execute("""
        INSERT INTO subscriptions 
            (id, user_id, locations, categories, min_price, max_price, 
             min_roi, min_cashflow, created_at, is_active)
        SELECT 
            id, user_id, locations, categories, min_price, max_price,
            min_roi, min_cashflow,
            datetime('now'), 1
        FROM subscription_old
    """)
    
    logger.info(f"✅ Migrated {cursor.rowcount} subscriptions")


def migrate_sent_listings(cursor):
    """Migrate sent_listings table to new schema."""
    logger.info("Migrating sent_listings table...")
    
    if not check_table_exists(cursor, 'sentlisting'):
        logger.warning("Old sentlisting table not found, skipping")
        return
    
    # Check if new table exists
    if check_table_exists(cursor, 'sent_listings'):
        logger.info("New sent_listings table already exists")
        
        # Copy data if new is empty
        cursor.execute("SELECT COUNT(*) FROM sent_listings")
        if cursor.fetchone()[0] == 0:
            logger.info("Copying data from old table...")
            try:
                cursor.execute("""
                    INSERT INTO sent_listings (listing_id, user_id, sent_at)
                    SELECT listing_id, user_id, datetime('now')
                    FROM sentlisting
                """)
                logger.info(f"✅ Copied {cursor.rowcount} sent listing records")
            except sqlite3.IntegrityError as e:
                logger.warning(f"Some duplicates skipped: {e}")
        return
    
    # Rename old table
    cursor.execute("ALTER TABLE sentlisting RENAME TO sentlisting_old")
    
    # Create new table with proper schema
    cursor.execute("""
        CREATE TABLE sent_listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id VARCHAR(500) NOT NULL,
            user_id INTEGER,
            sent_at TIMESTAMP NOT NULL,
            UNIQUE(listing_id, user_id)
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX idx_listing_id ON sent_listings(listing_id)")
    cursor.execute("CREATE INDEX idx_user_id_sl ON sent_listings(user_id)")
    cursor.execute("CREATE INDEX idx_sent_at ON sent_listings(sent_at)")
    
    # Copy data, handling duplicates
    cursor.execute("""
        INSERT OR IGNORE INTO sent_listings (listing_id, user_id, sent_at)
        SELECT DISTINCT listing_id, user_id, datetime('now')
        FROM sentlisting_old
    """)
    
    logger.info(f"✅ Migrated {cursor.rowcount} sent listing records")


def create_cache_metadata_table(cursor):
    """Create the new cache_metadata table."""
    logger.info("Creating cache_metadata table...")
    
    if check_table_exists(cursor, 'cache_metadata'):
        logger.info("cache_metadata table already exists")
        return
    
    cursor.execute("""
        CREATE TABLE cache_metadata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key VARCHAR(200) UNIQUE NOT NULL,
            last_refresh TIMESTAMP NOT NULL,
            listing_count INTEGER NOT NULL DEFAULT 0,
            error_count INTEGER NOT NULL DEFAULT 0,
            last_error VARCHAR(1000)
        )
    """)
    
    logger.info("✅ Created cache_metadata table")


def cleanup_old_tables(cursor):
    """Drop old tables after successful migration."""
    logger.info("\nCleaning up old tables...")
    
    old_tables = ['subscription_old', 'sentlisting_old']
    
    for table in old_tables:
        if check_table_exists(cursor, table):
            response = input(f"Drop old table '{table}'? (y/n): ")
            if response.lower() == 'y':
                cursor.execute(f"DROP TABLE {table}")
                logger.info(f"✅ Dropped {table}")
            else:
                logger.info(f"Keeping {table}")


def verify_migration(cursor):
    """Verify the migration was successful."""
    logger.info("\nVerifying migration...")
    
    # Check subscriptions
    cursor.execute("SELECT COUNT(*) FROM subscriptions")
    sub_count = cursor.fetchone()[0]
    logger.info(f"✅ Subscriptions: {sub_count} records")
    
    # Check sent_listings
    cursor.execute("SELECT COUNT(*) FROM sent_listings")
    sent_count = cursor.fetchone()[0]
    logger.info(f"✅ Sent listings: {sent_count} records")
    
    # Check indexes exist
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='index' AND name LIKE 'idx_%'
    """)
    indexes = cursor.fetchall()
    logger.info(f"✅ Indexes: {len(indexes)} created")
    
    # Check constraints
    cursor.execute("PRAGMA table_info(sent_listings)")
    columns = cursor.fetchall()
    has_primary_key = any(col[5] == 1 for col in columns)  # col[5] is pk flag
    
    if has_primary_key:
        logger.info("✅ Primary keys configured")
    else:
        logger.warning("⚠️  Primary keys may not be properly configured")


def main():
    """Run the migration."""
    print("=" * 60)
    print("DATABASE MIGRATION SCRIPT")
    print("=" * 60)
    print()
    print("This script will migrate your database from the old schema")
    print("to the new improved schema.")
    print()
    
    db_path = "bot.db"
    
    # Check if database exists
    import os
    if not os.path.exists(db_path):
        logger.info("No existing database found. Starting fresh!")
        logger.info("Run 'python bot_improved.py' to initialize the new database.")
        return 0
    
    # Confirm migration
    response = input("Proceed with migration? (y/n): ")
    if response.lower() != 'y':
        logger.info("Migration cancelled")
        return 0
    
    # Create backup
    logger.info("\n1. Creating backup...")
    if not backup_database(db_path):
        logger.error("Backup failed. Aborting migration.")
        return 1
    
    try:
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Run migrations
        logger.info("\n2. Running migrations...")
        migrate_subscriptions(cursor)
        migrate_sent_listings(cursor)
        create_cache_metadata_table(cursor)
        
        # Commit changes
        conn.commit()
        logger.info("\n3. Committed changes")
        
        # Verify
        verify_migration(cursor)
        
        # Cleanup
        cleanup_old_tables(cursor)
        conn.commit()
        
        logger.info("\n✅ Migration completed successfully!")
        logger.info("\nYou can now run: python bot_improved.py")
        
        conn.close()
        return 0
        
    except Exception as e:
        logger.error(f"\n❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        logger.info("\nYour original database is backed up.")
        logger.info("You can restore it if needed.")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
