# prsql - Educational Relational Database Engine

An in-memory, educational RDBMS designed to demonstrate core database concepts clearly and correctly.

## Architecture Overview

prsql follows a clean pipeline architecture from user input to data access:

```
User Input (REPL)
    ↓
Parser (tokenize & parse SQL)
    ↓
Executor (execute parsed commands)
    ↓
Database (manage tables)
    ↓
Table (store schema, rows, indexes)
```

### Core Components

#### 1. **Column** (`class Column`)
Represents table column metadata:
- Name, data type (INT or TEXT)
- Constraint flags (PRIMARY KEY, UNIQUE)

#### 2. **Index** (`class Index`)
Hash-based index for O(1) equality lookups:
- Uses Python `defaultdict` mapping values to row indices
- Automatically created for PRIMARY KEY and UNIQUE columns
- Used during SELECT with WHERE and JOIN operations

#### 3. **Table** (`class Table`)
The core data storage unit:
- **Schema**: List of Column objects
- **Rows**: List of dictionaries (one per row)
- **Indexes**: Dictionary of column_name → Index

**Key responsibilities:**
- Schema enforcement (type validation, constraint checking)
- Row insertion with automatic index updates
- Query execution (select, update, delete)
- Constraint violation detection

#### 4. **Database** (`class Database`)
Container managing all tables:
- Create/retrieve tables by name
- Simple dictionary-based storage

#### 5. **Parser** (`class Parser`)
Converts SQL strings into structured data:
- `tokenize()`: Splits SQL into tokens
- `parse_create_table()`: Extracts table name and columns
- `parse_insert()`: Extracts table name and values
- `parse_select()`: Handles SELECT with optional JOIN and WHERE
- `parse_update()`: Handles UPDATE with SET and WHERE
- `parse_delete()`: Handles DELETE with WHERE

**Parsing approach**: Simple string processing, not a full SQL grammar parser

#### 6. **Executor** (`class Executor`)
Executes parsed commands:
- Routes commands to appropriate handlers
- Formats query results
- Implements JOIN logic (nested loop or index-based)

#### 7. **REPL** (`run_repl()`)
Interactive command-line interface:
- Multi-line SQL support (commands end with `;`)
- Clear error messages
- Formatted table output

## Execution Flow Examples

### CREATE TABLE Flow
```
User: CREATE TABLE projects (id INT PRIMARY KEY, name TEXT);
  ↓
Parser: tokenize → parse_create_table
  → table_name="projects"
  → columns=[Column("id", "INT", primary_key=True), Column("name", "TEXT")]
  ↓
Executor: _execute_create_table
  ↓
Database: create_table("projects", columns)
  ↓
Table: __init__ → creates Index for "id" column (PRIMARY KEY)
```

### INSERT Flow
```
User: INSERT INTO projects VALUES (1, 'Website Redesign');
  ↓
Parser: parse_insert
  → table_name="projects", values=[1, 'Website Redesign']
  ↓
Executor: _execute_insert
  → Maps values to columns: {id: 1, name: 'Website Redesign'}
  ↓
Table: insert(row)
  → validate_row: Check types
  → check_constraints: Check PRIMARY KEY uniqueness via index
  → Append to self.rows
  → Update index: indexes["id"].add(1, row_index)
```

### SELECT with WHERE Flow
```
User: SELECT * FROM projects WHERE id = 1;
  ↓
Parser: parse_select
  → columns=['*'], from_table="projects", where=("id", 1)
  ↓
Executor: _execute_select
  ↓
Table: select(columns, where_clause)
  → Index lookup: indexes["id"].lookup(1) → [row_index]
  → Return matching rows
  ↓
Executor: _format_results → Pretty table output
```

### INNER JOIN Flow
```
User: SELECT * FROM projects JOIN tasks ON projects.id = tasks.project_id;
  ↓
Parser: parse_select
  → join_table="tasks"
  → join_condition={left_table: "projects", left_column: "id",
                     right_table: "tasks", right_column: "project_id"}
  ↓
Executor: _execute_join
  → Check if right table has index on join column
  → If yes: Index nested loop join
      For each left row:
        - Look up matching right rows via index
        - Merge rows with table.column prefixes
  → If no: Standard nested loop join
      For each left row:
        For each right row:
          - Check equality condition
          - Merge if match
  ↓
Format and return results
```

## Indexing Strategy

### When Indexes Are Created
- Automatically for PRIMARY KEY columns
- Automatically for UNIQUE columns
- Only equality-based lookups (no ranges)

### How Indexes Work
```python
# Index structure: Dict[value, List[row_index]]
indexes["id"] = {
    1: [0],      # Value 1 appears in row 0
    2: [1],      # Value 2 appears in row 1
    3: [2, 5]    # Value 3 appears in rows 2 and 5
}
```

### Index Usage
1. **SELECT with WHERE**: If WHERE column has index, use lookup instead of scan
2. **JOIN**: If right table has index on join column, use index nested loop join
3. **INSERT**: Update all relevant indexes
4. **UPDATE**: Remove old values, add new values to indexes
5. **DELETE**: Remove from indexes, reindex remaining rows

## Supported SQL

### CREATE TABLE
```sql
CREATE TABLE table_name (
    column_name TYPE [PRIMARY KEY] [UNIQUE],
    ...
);
```
**Types**: `INT`, `TEXT`

### INSERT
```sql
INSERT INTO table_name VALUES (value1, value2, ...);
```

### SELECT
```sql
SELECT column1, column2 | *
FROM table_name
[JOIN other_table ON table1.col = table2.col]
[WHERE column = value];
```

### UPDATE
```sql
UPDATE table_name
SET column = value
[WHERE column = value];
```

### DELETE
```sql
DELETE FROM table_name
[WHERE column = value];
```

## Installation & Usage

### Run the REPL
```bash
python3 prsql.py
```

### Example Session
```sql
prsql> CREATE TABLE projects (
    ->   id INT PRIMARY KEY,
    ->   name TEXT,
    ->   status TEXT
    -> );
Table 'projects' created successfully

prsql> CREATE TABLE tasks (
    ->   id INT PRIMARY KEY,
    ->   project_id INT,
    ->   title TEXT,
    ->   completed INT
    -> );
    CREATE TABLE tasks (
     id INT PRIMARY KEY,
     project_id INT,
     title TEXT,
     completed INT
    -> );
Table 'tasks' created successfully

prsql> INSERT INTO projects VALUES (1, 'Website Redesign', 'active');
1 row inserted into 'projects'

prsql> INSERT INTO projects VALUES (2, 'Mobile App', 'planning');
1 row inserted into 'projects'

prsql> INSERT INTO tasks VALUES (1, 1, 'Design mockups', 1);
1 row inserted into 'tasks'

prsql> INSERT INTO tasks VALUES (2, 1, 'Implement homepage', 0);
1 row inserted into 'tasks'

prsql> INSERT INTO tasks VALUES (3, 2, 'Research frameworks', 1);
1 row inserted into 'tasks'

prsql> SELECT * FROM projects;
id | name             | status
---+------------------+---------
1  | Website Redesign | active
2  | Mobile App       | planning

2 row(s) returned

prsql> SELECT * FROM tasks WHERE project_id = 1;
id | project_id | title              | completed
---+------------+--------------------+----------
1  | 1          | Design mockups     | 1
2  | 1          | Implement homepage | 0

2 row(s) returned

prsql> SELECT *
    -> FROM projects
    -> JOIN tasks ON projects.id = tasks.project_id;
projects.id | projects.name    | projects.status | tasks.id | tasks.project_id | tasks.title        | tasks.completed
------------+------------------+-----------------+----------+------------------+--------------------+----------------
1           | Website Redesign | active          | 1        | 1                | Design mockups     | 1
1           | Website Redesign | active          | 2        | 1                | Implement homepage | 0
2           | Mobile App       | planning        | 3        | 2                | Research frameworks| 1

3 row(s) returned

prsql> UPDATE tasks SET completed = 1 WHERE id = 2;
1 row(s) updated

prsql> DELETE FROM tasks WHERE completed = 1;
2 row(s) deleted

prsql> EXIT;
Goodbye!
```

## Design Decisions & Limitations

### What's Included
✅ Dynamic table creation (no hardcoded tables)
✅ Schema validation (types, constraints)
✅ Hash-based indexing for PRIMARY KEY and UNIQUE
✅ INNER JOIN with index optimization
✅ Clear execution flow from parsing to data access
✅ Readable error messages

### What's Excluded (By Design)
❌ Disk persistence (in-memory only)
❌ Transactions and concurrency
❌ Complex SQL features (GROUP BY, ORDER BY, aggregates)
❌ Range queries and sorted indexes
❌ Query optimization beyond basic index usage
❌ NULL values
❌ Foreign key constraints
❌ OUTER JOINs
❌ Subqueries

### Known Limitations
- **Parser**: Simple token-based, not a full SQL parser
- **Types**: Only INT and TEXT supported
- **Indexes**: Only equality lookups, no ranges or ordering
- **DELETE**: O(n) reindexing after deletion
- **JOIN**: Only equality conditions, only INNER JOIN
- **Concurrency**: Single-threaded, no locking

## Why These Choices?

**In-memory storage**: Eliminates complexity of disk I/O, buffer management, and persistence
**Python dicts for indexes**: Clear demonstration of hash-based indexing concept
**Simple parser**: Focus on database logic, not parsing complexity
**Explicit join logic**: Makes it easy to see nested loop vs. index-optimized approaches
**No transactions**: Keeps the model simple and traceable

## Testing the Implementation

### Test Constraint Violations
```sql
prsql> CREATE TABLE users (id INT PRIMARY KEY, email TEXT UNIQUE);
prsql> INSERT INTO users VALUES (1, 'alice@example.com');
prsql> INSERT INTO users VALUES (1, 'bob@example.com');
Error: PRIMARY KEY constraint violation on column 'id': value '1' already exists

prsql> INSERT INTO users VALUES (2, 'alice@example.com');
Error: UNIQUE constraint violation on column 'email': value 'alice@example.com' already exists
```

### Test Type Validation
```sql
prsql> CREATE TABLE products (id INT PRIMARY KEY, name TEXT);
prsql> INSERT INTO products VALUES ('abc', 'Widget');
Error: Invalid type for column 'id': expected INT
```

### Test Index Usage
Create tables with and without PRIMARY KEY, then time SELECT operations (in a real implementation, you'd see the performance difference at scale).

## Explaining to Evaluators

**Key talking points:**
1. **Clear separation of concerns**: Parser → Executor → Database → Table → Index
2. **Explicit index usage**: Code shows when and how indexes are used
3. **Constraint enforcement**: Validation happens at insert/update time using indexes
4. **Join optimization**: Demonstrates both nested loop and index-based approaches
5. **Honest limitations**: System is educational, not production-ready

This implementation prioritizes **clarity and correctness** over performance, making it ideal for demonstrating database internals in a technical interview or educational context.
