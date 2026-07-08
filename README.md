[![MseeP.ai Security Assessment Badge](https://mseep.net/pr/ajwinters-jsonmcp-badge.png)](https://mseep.ai/app/ajwinters-jsonmcp)

# jsonmcp

MCP server for inspecting JSON files without loading full content into context. Helps LLMs work with large JSON files by providing structure, keys, and targeted queries.

## Installation

```bash
pip install -e .
```

## Usage

Run the MCP server:

```bash
jsonmcp
```

## Tools

- **json_structure** - Get the schema/structure of a JSON file
- **json_keys** - List keys at a specific path
- **json_value** - Get a value at a specific path
- **json_query** - Query arrays with filters
- **json_stats** - Get file statistics (size, depth, counts)
