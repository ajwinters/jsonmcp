"""JSON inspection utilities."""

import json
from pathlib import Path
from typing import Any


class JSONInspector:
    """Inspect JSON files without loading full content into memory."""

    def _load_json(self, file_path: str) -> Any:
        """Load JSON from file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _navigate_path(self, data: Any, json_path: str) -> Any:
        """Navigate to a specific path in the JSON structure."""
        if not json_path:
            return data

        parts = json_path.split(".")
        current = data

        for part in parts:
            if isinstance(current, dict):
                if part not in current:
                    raise KeyError(f"Key '{part}' not found at path")
                current = current[part]
            elif isinstance(current, list):
                try:
                    index = int(part)
                    if index >= len(current):
                        raise IndexError(f"Index {index} out of range (array has {len(current)} items)")
                    current = current[index]
                except ValueError:
                    raise ValueError(f"Expected integer index for array, got '{part}'")
            else:
                raise TypeError(f"Cannot navigate into {type(current).__name__}")

        return current

    def _get_type_info(self, value: Any) -> str:
        """Get type information for a value."""
        if value is None:
            return "null"
        elif isinstance(value, bool):
            return "boolean"
        elif isinstance(value, int):
            return "integer"
        elif isinstance(value, float):
            return "number"
        elif isinstance(value, str):
            return f"string (len={len(value)})"
        elif isinstance(value, list):
            return f"array (len={len(value)})"
        elif isinstance(value, dict):
            return f"object (keys={len(value)})"
        else:
            return type(value).__name__

    def _build_structure(self, data: Any, max_depth: int, sample_array_items: int,
                         current_depth: int = 0, indent: int = 0) -> str:
        """Build a structure representation of the JSON."""
        prefix = "  " * indent

        if current_depth >= max_depth:
            return f"{prefix}... (max depth reached)"

        if data is None:
            return f"{prefix}null"
        elif isinstance(data, bool):
            return f"{prefix}boolean"
        elif isinstance(data, (int, float)):
            return f"{prefix}number"
        elif isinstance(data, str):
            return f"{prefix}string (len={len(data)})"
        elif isinstance(data, list):
            if not data:
                return f"{prefix}[] (empty array)"

            lines = [f"{prefix}array (len={len(data)}) ["]
            sample_count = min(sample_array_items, len(data))
            for i in range(sample_count):
                item_structure = self._build_structure(
                    data[i], max_depth, sample_array_items,
                    current_depth + 1, indent + 1
                )
                lines.append(f"{item_structure}")
            if len(data) > sample_count:
                lines.append(f"  {prefix}... ({len(data) - sample_count} more items)")
            lines.append(f"{prefix}]")
            return "\n".join(lines)
        elif isinstance(data, dict):
            if not data:
                return f"{prefix}{{}} (empty object)"

            lines = [f"{prefix}object (keys={len(data)}) {{"]
            for key, value in data.items():
                value_structure = self._build_structure(
                    value, max_depth, sample_array_items,
                    current_depth + 1, indent + 1
                )
                # For simple types, put on same line
                if isinstance(value, (str, int, float, bool, type(None))):
                    simple_type = self._get_type_info(value)
                    lines.append(f"  {prefix}\"{key}\": {simple_type}")
                else:
                    lines.append(f"  {prefix}\"{key}\":")
                    lines.append(value_structure)
            lines.append(f"{prefix}}}")
            return "\n".join(lines)
        else:
            return f"{prefix}{type(data).__name__}"

    def get_structure(self, file_path: str, max_depth: int = 3,
                      sample_array_items: int = 1) -> str:
        """Get the structure of a JSON file."""
        data = self._load_json(file_path)
        structure = self._build_structure(data, max_depth, sample_array_items)
        return f"Structure of {file_path}:\n\n{structure}"

    def get_keys(self, file_path: str, json_path: str = "") -> str:
        """Get keys at a specific path."""
        data = self._load_json(file_path)
        target = self._navigate_path(data, json_path)

        path_desc = json_path if json_path else "root"

        if isinstance(target, dict):
            keys = list(target.keys())
            key_info = []
            for key in keys:
                type_info = self._get_type_info(target[key])
                key_info.append(f"  \"{key}\": {type_info}")
            return f"Keys at '{path_desc}' ({len(keys)} keys):\n" + "\n".join(key_info)
        elif isinstance(target, list):
            return f"Path '{path_desc}' is an array with {len(target)} items. Use numeric indices (0, 1, 2...) to access elements."
        else:
            return f"Path '{path_desc}' is a {self._get_type_info(target)}, not an object or array."

    def get_value(self, file_path: str, json_path: str, max_size: int = 1000) -> str:
        """Get value at a specific path."""
        data = self._load_json(file_path)
        target = self._navigate_path(data, json_path)

        if isinstance(target, (dict, list)):
            json_str = json.dumps(target, indent=2)
            if len(json_str) > max_size:
                return f"Value at '{json_path}' ({self._get_type_info(target)}):\n{json_str[:max_size]}\n... (truncated, {len(json_str) - max_size} more characters)"
            return f"Value at '{json_path}':\n{json_str}"
        elif isinstance(target, str):
            if len(target) > max_size:
                return f"Value at '{json_path}' (string):\n\"{target[:max_size]}...\"\n(truncated, {len(target) - max_size} more characters)"
            return f"Value at '{json_path}': \"{target}\""
        else:
            return f"Value at '{json_path}': {json.dumps(target)}"

    def query(self, file_path: str, array_path: str, filter_key: str,
              filter_value: str, max_results: int = 5) -> str:
        """Query an array in the JSON file."""
        data = self._load_json(file_path)
        target = self._navigate_path(data, array_path)

        if not isinstance(target, list):
            return f"Path '{array_path}' is not an array."

        matches = []
        filter_value_lower = filter_value.lower()

        for i, item in enumerate(target):
            if isinstance(item, dict) and filter_key in item:
                item_value = item[filter_key]
                if isinstance(item_value, str) and filter_value_lower in item_value.lower():
                    matches.append((i, item))
                elif str(item_value).lower() == filter_value_lower:
                    matches.append((i, item))

            if len(matches) >= max_results:
                break

        if not matches:
            return f"No matches found for {filter_key}='{filter_value}' in {array_path}"

        results = [f"Found {len(matches)} match(es) for {filter_key}='{filter_value}' in {array_path}:\n"]
        for idx, item in matches:
            item_json = json.dumps(item, indent=2)
            if len(item_json) > 500:
                item_json = item_json[:500] + "\n  ... (truncated)"
            results.append(f"[{idx}]: {item_json}\n")

        return "\n".join(results)

    def get_stats(self, file_path: str) -> str:
        """Get statistics about a JSON file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = path.stat().st_size
        data = self._load_json(file_path)

        stats = {
            "file_size_bytes": file_size,
            "file_size_human": self._human_size(file_size),
            "root_type": type(data).__name__,
        }

        # Calculate depth and counts
        max_depth, total_keys, total_arrays, max_array_len = self._analyze_structure(data)
        stats["max_depth"] = max_depth
        stats["total_keys"] = total_keys
        stats["total_arrays"] = total_arrays
        stats["max_array_length"] = max_array_len

        if isinstance(data, dict):
            stats["root_keys"] = list(data.keys())
        elif isinstance(data, list):
            stats["root_array_length"] = len(data)

        lines = [f"Statistics for {file_path}:", ""]
        for key, value in stats.items():
            if isinstance(value, list):
                lines.append(f"  {key}: {', '.join(str(v) for v in value)}")
            else:
                lines.append(f"  {key}: {value}")

        return "\n".join(lines)

    def _analyze_structure(self, data: Any, current_depth: int = 0) -> tuple[int, int, int, int]:
        """Analyze structure and return (max_depth, total_keys, total_arrays, max_array_len)."""
        if isinstance(data, dict):
            max_depth = current_depth
            total_keys = len(data)
            total_arrays = 0
            max_array_len = 0

            for value in data.values():
                d, k, a, m = self._analyze_structure(value, current_depth + 1)
                max_depth = max(max_depth, d)
                total_keys += k
                total_arrays += a
                max_array_len = max(max_array_len, m)

            return max_depth, total_keys, total_arrays, max_array_len
        elif isinstance(data, list):
            max_depth = current_depth
            total_keys = 0
            total_arrays = 1
            max_array_len = len(data)

            for item in data:
                d, k, a, m = self._analyze_structure(item, current_depth + 1)
                max_depth = max(max_depth, d)
                total_keys += k
                total_arrays += a
                max_array_len = max(max_array_len, m)

            return max_depth, total_keys, total_arrays, max_array_len
        else:
            return current_depth, 0, 0, 0

    def _human_size(self, size_bytes: int) -> str:
        """Convert bytes to human readable format."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"
