import os

# Aislar siempre la base de datos de pruebas de stockbarrio_dev.db
os.environ["DATABASE_URL"] = "sqlite:///./stockbarrio_test.db"
