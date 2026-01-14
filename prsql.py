#!/usr/bin/env python3
"""
prsql - An educational, project-oriented relational database engine

This is a minimal in-memory RDBMS designed to demonstrate core database concepts:
- Dynamic table creation with schema enforcement
- Hash-based indexing
- Constraint enforcement (PRIMARY KEY, UNIQUE)
- INNER JOIN support
- SQL-like query interface

Architecture:
    User Input (REPL)
         ↓
    Parser (tokenize and parse SQL)
         ↓
    Executor (execute parsed commands)
         ↓
    Database (manage tables)
         ↓
    Table (store schema, rows, indexes)
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict


# ============================================================================
# DATA STRUCTURES
# ============================================================================

class Column:
    """Represents a table column with its metadata"""
    def __init__(self, name: str, data_type: str, is_primary_key: bool = False, is_unique: bool = False):
        self.name = name
        self.data_type = data_type.upper()
        self.is_primary_key = is_primary_key
        self.is_unique = is_unique

    def __repr__(self):
        flags = []
        if self.is_primary_key:
            flags.append("PRIMARY KEY")
        if self.is_unique:
            flags.append("UNIQUE")
        flag_str = f" [{', '.join(flags)}]" if flags else ""
        return f"{self.name} {self.data_type}{flag_str}"


class Index:
    """Hash-based index for fast equality lookups"""
    def __init__(self, column_name: str):
        self.column_name = column_name
        # Maps column_value -> list of row indices
        self.data: Dict[Any, List[int]] = defaultdict(list)

    def add(self, value: Any, row_index: int):
        """Add a value -> row_index mapping"""
        self.data[value].append(row_index)

    def lookup(self, value: Any) -> List[int]:
        """Find all row indices for a given value"""
        return self.data.get(value, [])

    def remove(self, value: Any, row_index: int):
        """Remove a specific row_index for a value"""
        if value in self.data:
            self.data[value] = [idx for idx in self.data[value] if idx != row_index]
            if not self.data[value]:
                del self.data[value]


class Table:
    """Represents a database table with schema, rows, and indexes"""
    def __init__(self, name: str, columns: List[Column]):
        self.name = name
        self.columns = columns
        self.column_map = {col.name: col for col in columns}
        self.rows: List[Dict[str, Any]] = []
        self.indexes: Dict[str, Index] = {}

        # Create indexes for PRIMARY KEY and UNIQUE columns
        for col in columns:
            if col.is_primary_key or col.is_unique:
                self.indexes[col.name] = Index(col.name)

    def get_column(self, name: str) -> Optional[Column]:
        """Get column metadata by name"""
        return self.column_map.get(name)

    def validate_row(self, row: Dict[str, Any]) -> None:
        """Validate row data against schema and constraints"""
        # Check all columns are present
        for col in self.columns:
            if col.name not in row:
                raise ValueError(f"Missing value for column '{col.name}'")

        # Type validation
        for col_name, value in row.items():
            col = self.column_map[col_name]
            if not self._validate_type(value, col.data_type):
                raise ValueError(f"Invalid type for column '{col_name}': expected {col.data_type}")

    def _validate_type(self, value: Any, expected_type: str) -> bool:
        """Check if value matches expected data type"""
        if expected_type == "INT":
            return isinstance(value, int)
        elif expected_type == "TEXT":
            return isinstance(value, str)
        return False

    def check_constraints(self, row: Dict[str, Any], skip_row_index: Optional[int] = None) -> None:
        """Check PRIMARY KEY and UNIQUE constraints"""
        for col in self.columns:
            value = row[col.name]

            if col.is_primary_key or col.is_unique:
                # Check if value already exists in index
                existing_indices = self.indexes[col.name].lookup(value)
                # Filter out the row we're updating (if applicable)
                if skip_row_index is not None:
                    existing_indices = [idx for idx in existing_indices if idx != skip_row_index]

                if existing_indices:
                    constraint_type = "PRIMARY KEY" if col.is_primary_key else "UNIQUE"
                    raise ValueError(f"{constraint_type} constraint violation on column '{col.name}': value '{value}' already exists")

    def insert(self, row: Dict[str, Any]) -> None:
        """Insert a new row"""
        self.validate_row(row)
        self.check_constraints(row)

        row_index = len(self.rows)
        self.rows.append(row)

        # Update indexes
        for col_name, index in self.indexes.items():
            index.add(row[col_name], row_index)

    def select(self, column_names: List[str], where_clause: Optional[Tuple[str, Any]] = None) -> List[Dict[str, Any]]:
        """Select rows, optionally filtered by WHERE clause"""
        # Determine which rows to scan
        if where_clause:
            col_name, value = where_clause
            # Use index if available
            if col_name in self.indexes:
                row_indices = self.indexes[col_name].lookup(value)
                matching_rows = [self.rows[idx] for idx in row_indices]
            else:
                # Full table scan
                matching_rows = [row for row in self.rows if row.get(col_name) == value]
        else:
            matching_rows = self.rows

        # Project columns
        if column_names == ['*']:
            return matching_rows
        else:
            return [{col: row[col] for col in column_names if col in row} for row in matching_rows]

    def update(self, set_clause: Dict[str, Any], where_clause: Optional[Tuple[str, Any]] = None) -> int:
        """Update rows matching WHERE clause"""
        # Find matching rows
        if where_clause:
            col_name, value = where_clause
            if col_name in self.indexes:
                row_indices = self.indexes[col_name].lookup(value)
            else:
                row_indices = [i for i, row in enumerate(self.rows) if row.get(col_name) == value]
        else:
            row_indices = list(range(len(self.rows)))

        updated_count = 0
        for idx in row_indices:
            old_row = self.rows[idx]
            new_row = {**old_row, **set_clause}

            # Validate new row
            self.validate_row(new_row)
            self.check_constraints(new_row, skip_row_index=idx)

            # Update indexes
            for col_name in set_clause.keys():
                if col_name in self.indexes:
                    self.indexes[col_name].remove(old_row[col_name], idx)
                    self.indexes[col_name].add(new_row[col_name], idx)

            self.rows[idx] = new_row
            updated_count += 1

        return updated_count

    def delete(self, where_clause: Optional[Tuple[str, Any]] = None) -> int:
        """Delete rows matching WHERE clause"""
        # Find matching rows
        if where_clause:
            col_name, value = where_clause
            if col_name in self.indexes:
                row_indices = self.indexes[col_name].lookup(value)
            else:
                row_indices = [i for i, row in enumerate(self.rows) if row.get(col_name) == value]
        else:
            row_indices = list(range(len(self.rows)))

        # Delete in reverse order to maintain indices
        for idx in sorted(row_indices, reverse=True):
            row = self.rows[idx]
            # Remove from indexes
            for col_name, index in self.indexes.items():
                index.remove(row[col_name], idx)
            # Remove row
            del self.rows[idx]

            # Reindex all rows after this one
            for col_name, index in self.indexes.items():
                # Decrement all indices > idx
                new_data = defaultdict(list)
                for value, indices in index.data.items():
                    new_data[value] = [i - 1 if i > idx else i for i in indices]
                index.data = new_data

        return len(row_indices)


class Database:
    """Container for all tables"""
    def __init__(self):
        self.tables: Dict[str, Table] = {}

    def create_table(self, name: str, columns: List[Column]) -> None:
        """Create a new table"""
        if name in self.tables:
            raise ValueError(f"Table '{name}' already exists")
        self.tables[name] = Table(name, columns)

    def get_table(self, name: str) -> Table:
        """Get a table by name"""
        if name not in self.tables:
            raise ValueError(f"Table '{name}' does not exist")
        return self.tables[name]

    def table_exists(self, name: str) -> bool:
        """Check if a table exists"""
        return name in self.tables


# ============================================================================
# PARSER
# ============================================================================

class Parser:
    """Simple SQL-like parser"""

    @staticmethod
    def tokenize(sql: str) -> List[str]:
        """Split SQL into tokens"""
        # Remove extra whitespace and split on spaces, but preserve quoted strings
        sql = sql.strip()
        tokens = []
        current_token = ""
        in_quotes = False

        for char in sql:
            if char in ('"', "'"):
                in_quotes = not in_quotes
                current_token += char
            elif char in (' ', '\n', '\t', ',', '(', ')', ';', '=') and not in_quotes:
                if current_token:
                    tokens.append(current_token)
                    current_token = ""
                if char in (',', '(', ')', ';', '='):
                    tokens.append(char)
            else:
                current_token += char

        if current_token:
            tokens.append(current_token)

        return [t for t in tokens if t.strip()]

    @staticmethod
    def parse_create_table(tokens: List[str]) -> Tuple[str, List[Column]]:
        """Parse CREATE TABLE statement"""
        # Expected: CREATE TABLE table_name ( col1 TYPE [constraints], ... )
        if tokens[0].upper() != "CREATE" or tokens[1].upper() != "TABLE":
            raise SyntaxError("Expected CREATE TABLE")

        table_name = tokens[2]

        if tokens[3] != "(":
            raise SyntaxError("Expected '(' after table name")

        # Find matching closing parenthesis
        paren_count = 1
        end_idx = 4
        for i in range(4, len(tokens)):
            if tokens[i] == "(":
                paren_count += 1
            elif tokens[i] == ")":
                paren_count -= 1
                if paren_count == 0:
                    end_idx = i
                    break

        # Parse column definitions
        col_tokens = tokens[4:end_idx]
        columns = []
        i = 0

        while i < len(col_tokens):
            col_name = col_tokens[i]
            col_type = col_tokens[i + 1].upper()
            is_primary_key = False
            is_unique = False

            i += 2

            # Check for constraints
            while i < len(col_tokens) and col_tokens[i] != ",":
                if col_tokens[i].upper() == "PRIMARY" and i + 1 < len(col_tokens) and col_tokens[i + 1].upper() == "KEY":
                    is_primary_key = True
                    i += 2
                elif col_tokens[i].upper() == "UNIQUE":
                    is_unique = True
                    i += 1
                else:
                    i += 1

            columns.append(Column(col_name, col_type, is_primary_key, is_unique))

            # Skip comma
            if i < len(col_tokens) and col_tokens[i] == ",":
                i += 1

        return table_name, columns

    @staticmethod
    def parse_insert(tokens: List[str]) -> Tuple[str, List[Any]]:
        """Parse INSERT INTO statement"""
        # Expected: INSERT INTO table_name VALUES ( val1, val2, ... )
        if tokens[0].upper() != "INSERT" or tokens[1].upper() != "INTO":
            raise SyntaxError("Expected INSERT INTO")

        table_name = tokens[2]

        if tokens[3].upper() != "VALUES":
            raise SyntaxError("Expected VALUES")

        if tokens[4] != "(":
            raise SyntaxError("Expected '(' after VALUES")

        # Find values between parentheses
        values = []
        i = 5
        while i < len(tokens) and tokens[i] != ")":
            if tokens[i] != ",":
                value = Parser._parse_value(tokens[i])
                values.append(value)
            i += 1

        return table_name, values

    @staticmethod
    def parse_select(tokens: List[str]) -> Dict[str, Any]:
        """Parse SELECT statement"""
        # Expected: SELECT col1, col2 FROM table [JOIN ...] [WHERE ...]
        if tokens[0].upper() != "SELECT":
            raise SyntaxError("Expected SELECT")

        result = {
            'columns': [],
            'from_table': None,
            'join_table': None,
            'join_condition': None,
            'where': None
        }

        # Parse column list
        i = 1
        while i < len(tokens) and tokens[i].upper() != "FROM":
            if tokens[i] != ",":
                result['columns'].append(tokens[i])
            i += 1

        # Parse FROM
        i += 1  # Skip FROM
        result['from_table'] = tokens[i]
        i += 1

        # Parse optional JOIN
        if i < len(tokens) and tokens[i].upper() == "JOIN":
            i += 1
            result['join_table'] = tokens[i]
            i += 1

            if i < len(tokens) and tokens[i].upper() == "ON":
                i += 1
                # Parse join condition: table1.col1 = table2.col2
                left_part = tokens[i].split('.')
                i += 1  # Skip =
                i += 1
                right_part = tokens[i].split('.')
                result['join_condition'] = {
                    'left_table': left_part[0],
                    'left_column': left_part[1],
                    'right_table': right_part[0],
                    'right_column': right_part[1]
                }
                i += 1

        # Parse optional WHERE
        if i < len(tokens) and tokens[i].upper() == "WHERE":
            i += 1
            col_name = tokens[i]
            i += 1  # Skip =
            i += 1
            value = Parser._parse_value(tokens[i])
            result['where'] = (col_name, value)

        return result

    @staticmethod
    def parse_update(tokens: List[str]) -> Tuple[str, Dict[str, Any], Optional[Tuple[str, Any]]]:
        """Parse UPDATE statement"""
        # Expected: UPDATE table SET col=value [WHERE col=value]
        if tokens[0].upper() != "UPDATE":
            raise SyntaxError("Expected UPDATE")

        table_name = tokens[1]

        if tokens[2].upper() != "SET":
            raise SyntaxError("Expected SET")

        # Parse SET clause
        set_clause = {}
        i = 3
        while i < len(tokens) and tokens[i].upper() != "WHERE":
            col_name = tokens[i]
            i += 1  # Skip =
            i += 1
            value = Parser._parse_value(tokens[i])
            set_clause[col_name] = value
            i += 1
            if i < len(tokens) and tokens[i] == ",":
                i += 1

        # Parse optional WHERE
        where_clause = None
        if i < len(tokens) and tokens[i].upper() == "WHERE":
            i += 1
            col_name = tokens[i]
            i += 1  # Skip =
            i += 1
            value = Parser._parse_value(tokens[i])
            where_clause = (col_name, value)

        return table_name, set_clause, where_clause

    @staticmethod
    def parse_delete(tokens: List[str]) -> Tuple[str, Optional[Tuple[str, Any]]]:
        """Parse DELETE statement"""
        # Expected: DELETE FROM table [WHERE col=value]
        if tokens[0].upper() != "DELETE" or tokens[1].upper() != "FROM":
            raise SyntaxError("Expected DELETE FROM")

        table_name = tokens[2]

        # Parse optional WHERE
        where_clause = None
        if len(tokens) > 3 and tokens[3].upper() == "WHERE":
            col_name = tokens[4]
            # Skip =
            value = Parser._parse_value(tokens[6])
            where_clause = (col_name, value)

        return table_name, where_clause

    @staticmethod
    def _parse_value(token: str) -> Any:
        """Convert token to appropriate Python type"""
        # Remove quotes for strings
        if token.startswith('"') or token.startswith("'"):
            return token[1:-1]
        # Try to parse as int
        try:
            return int(token)
        except ValueError:
            return token


# ============================================================================
# EXECUTOR
# ============================================================================

class Executor:
    """Executes parsed SQL commands"""

    def __init__(self, database: Database):
        self.database = database

    def execute(self, sql: str) -> str:
        """Execute a SQL statement and return result message"""
        tokens = Parser.tokenize(sql)

        if not tokens:
            return ""

        command = tokens[0].upper()

        try:
            if command == "CREATE":
                return self._execute_create_table(tokens)
            elif command == "INSERT":
                return self._execute_insert(tokens)
            elif command == "SELECT":
                return self._execute_select(tokens)
            elif command == "UPDATE":
                return self._execute_update(tokens)
            elif command == "DELETE":
                return self._execute_delete(tokens)
            else:
                return f"Unknown command: {command}"
        except Exception as e:
            return f"Error: {str(e)}"

    def _execute_create_table(self, tokens: List[str]) -> str:
        """Execute CREATE TABLE"""
        table_name, columns = Parser.parse_create_table(tokens)
        self.database.create_table(table_name, columns)
        return f"Table '{table_name}' created successfully"

    def _execute_insert(self, tokens: List[str]) -> str:
        """Execute INSERT"""
        table_name, values = Parser.parse_insert(tokens)
        table = self.database.get_table(table_name)

        # Create row dict
        row = {col.name: values[i] for i, col in enumerate(table.columns)}
        table.insert(row)

        return f"1 row inserted into '{table_name}'"

    def _execute_select(self, tokens: List[str]) -> str:
        """Execute SELECT"""
        parsed = Parser.parse_select(tokens)

        # Handle JOIN
        if parsed['join_table']:
            return self._execute_join(parsed)

        # Simple SELECT
        table = self.database.get_table(parsed['from_table'])
        rows = table.select(parsed['columns'], parsed['where'])

        return self._format_results(parsed['columns'], rows, table)

    def _execute_join(self, parsed: Dict[str, Any]) -> str:
        """Execute INNER JOIN"""
        left_table = self.database.get_table(parsed['from_table'])
        right_table = self.database.get_table(parsed['join_table'])

        join_cond = parsed['join_condition']
        left_col = join_cond['left_column']
        right_col = join_cond['right_column']

        # Determine which table to use for index lookup
        # If right table has an index on join column, use it
        if right_col in right_table.indexes:
            # Index nested loop join
            result_rows = []
            for left_row in left_table.rows:
                join_value = left_row[left_col]
                right_indices = right_table.indexes[right_col].lookup(join_value)
                for right_idx in right_indices:
                    right_row = right_table.rows[right_idx]
                    # Merge rows with table prefixes
                    merged = {}
                    for k, v in left_row.items():
                        merged[f"{left_table.name}.{k}"] = v
                    for k, v in right_row.items():
                        merged[f"{right_table.name}.{k}"] = v
                    result_rows.append(merged)
        else:
            # Nested loop join (no index)
            result_rows = []
            for left_row in left_table.rows:
                for right_row in right_table.rows:
                    if left_row[left_col] == right_row[right_col]:
                        merged = {}
                        for k, v in left_row.items():
                            merged[f"{left_table.name}.{k}"] = v
                        for k, v in right_row.items():
                            merged[f"{right_table.name}.{k}"] = v
                        result_rows.append(merged)

        # Format output
        if not result_rows:
            return "No rows found"

        # Determine columns to display
        if parsed['columns'] == ['*']:
            display_cols = sorted(result_rows[0].keys())
        else:
            display_cols = parsed['columns']

        # Build result table
        col_widths = {col: len(col) for col in display_cols}
        for row in result_rows:
            for col in display_cols:
                col_widths[col] = max(col_widths[col], len(str(row.get(col, ''))))

        # Header
        header = " | ".join(col.ljust(col_widths[col]) for col in display_cols)
        separator = "-+-".join("-" * col_widths[col] for col in display_cols)

        # Rows
        rows_str = []
        for row in result_rows:
            rows_str.append(" | ".join(str(row.get(col, '')).ljust(col_widths[col]) for col in display_cols))

        return f"{header}\n{separator}\n" + "\n".join(rows_str) + f"\n\n{len(result_rows)} row(s) returned"

    def _execute_update(self, tokens: List[str]) -> str:
        """Execute UPDATE"""
        table_name, set_clause, where_clause = Parser.parse_update(tokens)
        table = self.database.get_table(table_name)
        count = table.update(set_clause, where_clause)
        return f"{count} row(s) updated"

    def _execute_delete(self, tokens: List[str]) -> str:
        """Execute DELETE"""
        table_name, where_clause = Parser.parse_delete(tokens)
        table = self.database.get_table(table_name)
        count = table.delete(where_clause)
        return f"{count} row(s) deleted"

    def _format_results(self, columns: List[str], rows: List[Dict[str, Any]], table: Table) -> str:
        """Format SELECT results as a text table"""
        if not rows:
            return "No rows found"

        # Determine columns to display
        if columns == ['*']:
            display_cols = [col.name for col in table.columns]
        else:
            display_cols = columns

        # Calculate column widths
        col_widths = {col: len(col) for col in display_cols}
        for row in rows:
            for col in display_cols:
                col_widths[col] = max(col_widths[col], len(str(row.get(col, ''))))

        # Build header
        header = " | ".join(col.ljust(col_widths[col]) for col in display_cols)
        separator = "-+-".join("-" * col_widths[col] for col in display_cols)

        # Build rows
        rows_str = []
        for row in rows:
            rows_str.append(" | ".join(str(row.get(col, '')).ljust(col_widths[col]) for col in display_cols))

        return f"{header}\n{separator}\n" + "\n".join(rows_str) + f"\n\n{len(rows)} row(s) returned"


# ============================================================================
# REPL
# ============================================================================

def run_repl():
    """Interactive REPL for prsql"""
    database = Database()
    executor = Executor(database)

    print("=" * 60)
    print("Welcome to prsql - An Educational RDBMS")
    print("=" * 60)
    print("Type SQL commands ending with ';'")
    print("Type 'EXIT' or 'QUIT' to exit")
    print("=" * 60)
    print()

    buffer = ""

    while True:
        try:
            if buffer:
                line = input("    -> ")
            else:
                line = input("prsql> ")

            # Check for exit commands
            if line.strip().upper() in ("EXIT", "QUIT", "EXIT;", "QUIT;"):
                print("Goodbye!")
                break

            buffer += " " + line

            # Execute when we see a semicolon
            if ";" in buffer:
                sql = buffer.strip()
                if sql.endswith(";"):
                    sql = sql[:-1]  # Remove semicolon

                result = executor.execute(sql)
                print(result)
                print()

                buffer = ""

        except KeyboardInterrupt:
            print("\nUse EXIT or QUIT to exit")
            buffer = ""
        except EOFError:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {str(e)}")
            buffer = ""


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    run_repl()
