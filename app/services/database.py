import mysql.connector
from mysql.connector import Error
import os
from typing import List, Dict, Any, Optional


class DatabaseConnection:
    """
    A class for managing MySQL database connections with open and close methods.
    Supports context manager pattern for automatic resource cleanup.
    """
    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Initialize database connection parameters.
        
        Args:
            host: Database host address
            port: Database port number
            database: Database name
            user: Database username
            password: Database password (read from env if not provided)
        """
        # Lightweight .env loader (no external dependency). Only sets vars not already set.
        def _load_env_file(file_path: str = ".env") -> None:
            try:
                if not os.path.exists(file_path):
                    return
                with open(file_path, "r", encoding="utf-8") as env_file:
                    for raw_line in env_file:
                        line = raw_line.strip()
                        if not line or line.startswith("#") or "=" not in line:
                            continue
                        key, value = line.split("=", 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        if key and key not in os.environ:
                            os.environ[key] = value
            except Exception:
                # Silently ignore .env parsing issues to avoid breaking runtime
                pass

        _load_env_file()

        # Prefer explicit args; otherwise read from environment variables
        env_host = os.getenv("DB_HOST")
        env_port = os.getenv("DB_PORT")
        env_database = os.getenv("DB_NAME")
        env_user = os.getenv("DB_USER")
        env_password = os.getenv("DB_PASSWORD")

        self.host = host or env_host
        self.user = user or env_user
        self.database = database or env_database
        # Convert port if provided as string
        _port_value = port if isinstance(port, int) or port is None else None
        if _port_value is None and env_port is not None:
            try:
                _port_value = int(env_port)
            except ValueError:
                raise ValueError("Invalid MYSQL_PORT/DB_PORT: must be an integer")
        self.port = _port_value
        self.password = password or env_password

        # Validate all required values are present to avoid implicit hardcoded defaults
        missing: List[str] = []
        if not self.host:
            missing.append("MYSQL_HOST or DB_HOST")
        if self.port is None:
            missing.append("MYSQL_PORT or DB_PORT")
        if not self.database:
            missing.append("MYSQL_DATABASE, MYSQL_DB or DB_NAME")
        if not self.user:
            missing.append("MYSQL_USER or DB_USER")
        if not self.password:
            missing.append("MYSQL_PASSWORD, MYSQL_ROOT_PASSWORD or DB_PASSWORD")
        if missing:
            raise ValueError(
                "Missing required database configuration from environment: "
                + ", ".join(missing)
            )
        self.connection: Optional[mysql.connector.MySQLConnection] = None
        self.cursor: Optional[mysql.connector.cursor.MySQLCursor] = None
    
    def open(self) -> bool:
        """
        Open a database connection.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            
            if self.connection.is_connected():
                self.cursor = self.connection.cursor(dictionary=True)
                print(f"Successfully connected to database '{self.database}'")
                return True
            else:
                print("Failed to establish database connection")
                return False
                
        except Error as e:
            print(f"Error connecting to database: {e}")
            return False
    
    def close(self) -> None:
        """
        Close the database connection and cursor.
        """
        try:
            if self.cursor:
                self.cursor.close()
                self.cursor = None
                print("Cursor closed")
            
            if self.connection and self.connection.is_connected():
                self.connection.close()
                self.connection = None
                print("Database connection closed")
                
        except Error as e:
            print(f"Error closing database connection: {e}")
    
    def is_connected(self) -> bool:
        """
        Check if the connection is active.
        
        Returns:
            bool: True if connected, False otherwise
        """
        return self.connection is not None and self.connection.is_connected()
    
    def __enter__(self):
        """
        Context manager entry - opens connection.
        """
        self.open()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Context manager exit - closes connection.
        """
        self.close()
        return False
    
    def execute_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query and return results.
        
        Args:
            query: SQL SELECT query string
            
        Returns:
            List of dictionaries with query results
        """
        if not self.is_connected():
            print("Database not connected. Call open() first.")
            return []
        
        try:
            print(f"Executing: {query}")
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            print(f"Retrieved {len(results)} rows.")
            return results
        except Error as e:
            print(f"Error executing query: {e}")
            return []