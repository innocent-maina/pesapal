"""
test_join.py - Test script to verify JOIN functionality

Run this to ensure JOIN operations work correctly.
"""

from models import Database, Column
from executor import Executor


def test_join():
    """Test INNER JOIN with indexed and non-indexed columns"""

    db = Database()
    executor = Executor(db)

    print("=" * 60)
    print("Testing JOIN Functionality")
    print("=" * 60)
    print()

    # Create tables
    print("1. Creating tables...")
    result = executor.execute("""
        CREATE TABLE users (
            id INT PRIMARY KEY,
            name TEXT,
            dept_id INT
        )
    """)
    print(result)

    result = executor.execute("""
        CREATE TABLE departments (
            id INT PRIMARY KEY,
            dept_name TEXT
        )
    """)
    print(result)
    print()

    # Insert data
    print("2. Inserting data...")
    executor.execute("INSERT INTO users VALUES (1, 'Alice', 10)")
    executor.execute("INSERT INTO users VALUES (2, 'Bob', 20)")
    executor.execute("INSERT INTO users VALUES (3, 'Charlie', 10)")

    executor.execute("INSERT INTO departments VALUES (10, 'Engineering')")
    executor.execute("INSERT INTO departments VALUES (20, 'Sales')")
    print("Data inserted")
    print()

    # Test JOIN with indexed column (departments.id is PRIMARY KEY)
    print("3. Testing JOIN with indexed column...")
    result = executor.execute("""
        SELECT *
        FROM users
        JOIN departments ON users.dept_id = departments.id
    """)
    print(result)
    print()

    # Test JOIN with WHERE clause
    print("4. Testing JOIN with WHERE clause...")
    result = executor.execute("""
        SELECT users.name, departments.dept_name
        FROM users
        JOIN departments ON users.dept_id = departments.id
        WHERE users.name = 'Alice'
    """)
    print(result)
    print()

    print("=" * 60)
    print("JOIN Test Complete!")
    print("=" * 60)


if __name__ == "__main__":
    test_join()
