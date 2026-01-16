"""
demo.py - Comprehensive demonstration of prsql features

Demonstrates all required features:
1. Table declaration with column types (INT, TEXT)
2. CRUD operations (CREATE, INSERT, SELECT, UPDATE, DELETE)
3. Basic indexing (hash-based on PRIMARY KEY and UNIQUE)
4. Primary and unique key constraints
5. INNER JOIN with index optimization
6. SQL-like interface
"""

from models import Database
from executor import Executor


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def demo():
    """Run comprehensive demonstration"""

    db = Database()
    executor = Executor(db)

    print("\n" + "=" * 70)
    print("  PRSQL - Educational RDBMS Demonstration")
    print("=" * 70)

    # ========================================================================
    # 1. TABLE DECLARATION WITH COLUMN TYPES
    # ========================================================================
    print_section("1. Table Declaration with Column Types (INT, TEXT)")

    print("Creating 'employees' table with PRIMARY KEY and UNIQUE constraints:")
    result = executor.execute("""
        CREATE TABLE employees (
            id INT PRIMARY KEY,
            name TEXT,
            email TEXT UNIQUE,
            department_id INT
        )
    """)
    print(result)

    print("\nCreating 'departments' table:")
    result = executor.execute("""
        CREATE TABLE departments (
            id INT PRIMARY KEY,
            name TEXT,
            budget INT
        )
    """)
    print(result)

    # ========================================================================
    # 2. INSERT (CREATE in CRUD)
    # ========================================================================
    print_section("2. INSERT Operations (Create in CRUD)")

    print("Inserting departments:")
    executor.execute("INSERT INTO departments VALUES (1, 'Engineering', 500000)")
    executor.execute("INSERT INTO departments VALUES (2, 'Sales', 300000)")
    executor.execute("INSERT INTO departments VALUES (3, 'Marketing', 200000)")
    print("3 departments inserted")

    print("\nInserting employees:")
    executor.execute("INSERT INTO employees VALUES (101, 'Alice Smith', 'alice@company.com', 1)")
    executor.execute("INSERT INTO employees VALUES (102, 'Bob Jones', 'bob@company.com', 2)")
    executor.execute("INSERT INTO employees VALUES (103, 'Charlie Brown', 'charlie@company.com', 1)")
    executor.execute("INSERT INTO employees VALUES (104, 'Diana Prince', 'diana@company.com', 3)")
    print("4 employees inserted")

    # ========================================================================
    # 3. SELECT (READ in CRUD)
    # ========================================================================
    print_section("3. SELECT Operations (Read in CRUD)")

    print("SELECT * FROM departments:")
    result = executor.execute("SELECT * FROM departments")
    print(result)

    print("\nSELECT with WHERE clause (uses index on PRIMARY KEY):")
    result = executor.execute("SELECT * FROM employees WHERE id = 102")
    print(result)

    print("\nSELECT specific columns:")
    result = executor.execute("SELECT name, email FROM employees")
    print(result)

    # ========================================================================
    # 4. PRIMARY KEY CONSTRAINT
    # ========================================================================
    print_section("4. Primary Key Constraint Enforcement")

    print("Attempting to insert duplicate PRIMARY KEY (id=101):")
    result = executor.execute("INSERT INTO employees VALUES (101, 'Eve Adams', 'eve@company.com', 2)")
    print(result)

    # ========================================================================
    # 5. UNIQUE CONSTRAINT
    # ========================================================================
    print_section("5. Unique Key Constraint Enforcement")

    print("Attempting to insert duplicate UNIQUE email:")
    result = executor.execute("INSERT INTO employees VALUES (105, 'Frank Miller', 'alice@company.com', 1)")
    print(result)

    # ========================================================================
    # 6. INDEXING DEMONSTRATION
    # ========================================================================
    print_section("6. Hash-Based Indexing")

    print("Indexes are automatically created on PRIMARY KEY and UNIQUE columns")
    print("\nDemonstrating O(1) lookup using index on 'id' (PRIMARY KEY):")
    result = executor.execute("SELECT * FROM employees WHERE id = 103")
    print(result)
    print("^ This lookup is O(1) due to hash index, not O(n) table scan")

    print("\nDemonstrating O(1) lookup using index on 'email' (UNIQUE):")
    result = executor.execute("SELECT * FROM employees WHERE email = 'bob@company.com'")
    print(result)
    print("^ This lookup is also O(1) due to hash index")

    # ========================================================================
    # 7. INNER JOIN
    # ========================================================================
    print_section("7. INNER JOIN with Index Optimization")

    print("JOIN employees with departments (uses index on departments.id):")
    result = executor.execute("""
        SELECT *
        FROM employees
        JOIN departments ON employees.department_id = departments.id
    """)
    print(result)

    print("\nJOIN with specific columns:")
    result = executor.execute("""
        SELECT employees.name, departments.name
        FROM employees
        JOIN departments ON employees.department_id = departments.id
    """)
    print(result)

    print("\nJOIN with WHERE clause:")
    result = executor.execute("""
        SELECT employees.name, departments.name
        FROM employees
        JOIN departments ON employees.department_id = departments.id
        WHERE employees.name = 'Alice Smith'
    """)
    print(result)

    # ========================================================================
    # 8. UPDATE (UPDATE in CRUD)
    # ========================================================================
    print_section("8. UPDATE Operations (Update in CRUD)")

    print("Before update - Bob's department:")
    result = executor.execute("SELECT * FROM employees WHERE id = 102")
    print(result)

    print("\nUpdating Bob's department to Engineering (id=1):")
    result = executor.execute("UPDATE employees SET department_id = 1 WHERE id = 102")
    print(result)

    print("\nAfter update:")
    result = executor.execute("SELECT * FROM employees WHERE id = 102")
    print(result)

    # ========================================================================
    # 9. DELETE (DELETE in CRUD)
    # ========================================================================
    print_section("9. DELETE Operations (Delete in CRUD)")

    print("Before delete - All employees:")
    result = executor.execute("SELECT name FROM employees")
    print(result)

    print("\nDeleting employee with id=104:")
    result = executor.execute("DELETE FROM employees WHERE id = 104")
    print(result)

    print("\nAfter delete:")
    result = executor.execute("SELECT name FROM employees")
    print(result)

    # ========================================================================
    # SUMMARY
    # ========================================================================
    print_section("Summary - All Requirements Met")

    print("✓ Table declaration with column types (INT, TEXT)")
    print("✓ CRUD operations:")
    print("  - CREATE: INSERT INTO")
    print("  - READ:   SELECT")
    print("  - UPDATE: UPDATE")
    print("  - DELETE: DELETE FROM")
    print("✓ Basic indexing (hash-based on PRIMARY KEY and UNIQUE)")
    print("✓ Primary key constraint enforcement")
    print("✓ Unique key constraint enforcement")
    print("✓ INNER JOIN with index optimization")
    print("✓ SQL-like interface")
    print("✓ Interactive REPL mode (repl.py)")
    print("✓ Web app demonstration (api.py with FastAPI)")

    print("\n" + "=" * 70)
    print("  Demo Complete!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    demo()
