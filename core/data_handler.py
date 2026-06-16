"""
core/data_handler.py
────────────────────
Handles all data I/O:
  • Efficiently loading large .xlsx / .xls / .csv files with pandas
  • Stripping whitespace, dropping empties, deduplicating
  • Extracting & validating phone numbers for the campaign

Designed to handle files with hundreds of thousands (lakhs) of rows
without blocking the GUI (called from background threads).
"""

import os
import pandas as pd

from utils.helpers import clean_phone_number


class DataHandler:
    """Encapsulates file loading and phone-number extraction logic."""

    SUPPORTED = {".xlsx", ".xls", ".csv"}

    # ── File Loading ───────────────────────────────────────────────────────────

    def load_file(self, file_path: str) -> tuple[pd.DataFrame, dict]:
        """
        Load an Excel or CSV file into a pandas DataFrame.

        All columns are read as strings to preserve phone number formatting
        (e.g. leading zeros, special formats). Whitespace is stripped and
        fully-empty rows are dropped.

        Args:
            file_path: Absolute path to the data file.

        Returns:
            A tuple of (DataFrame, stats_dict).

        Raises:
            ValueError: If the file extension is not supported.
            Exception:  Any pandas read error is propagated to the caller.
        """
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in self.SUPPORTED:
            raise ValueError(
                f"Unsupported file type: '{ext}'. "
                f"Please use one of: {', '.join(self.SUPPORTED)}"
            )

        # ── Read file ─────────────────────────────────────────────────────────
        if ext == ".csv":
            df = pd.read_csv(file_path, dtype=str, low_memory=False)

        elif ext == ".xls":
            df = pd.read_excel(file_path, engine="xlrd", dtype=str)

        else:  # .xlsx
            df = pd.read_excel(file_path, engine="openpyxl", dtype=str)

        # ── Clean ─────────────────────────────────────────────────────────────
        # Strip leading/trailing whitespace from every string cell
        obj_cols = df.select_dtypes(include="object").columns
        df[obj_cols] = df[obj_cols].apply(lambda col: col.str.strip())

        # Drop rows that are entirely empty
        df = df.dropna(how="all").reset_index(drop=True)

        return df, self._compute_stats(df)

    # ── Statistics ─────────────────────────────────────────────────────────────

    def _compute_stats(self, df: pd.DataFrame) -> dict:
        """Return basic statistics about the raw, unfiltered dataset."""
        total = len(df)
        duplicates = int(df.duplicated().sum())
        return {
            "total":      total,
            "valid":      total - duplicates,   # approximate before phone validation
            "duplicates": duplicates,
            "invalid":    0,                     # refined in extract_phone_list()
        }

    # ── Phone Extraction ───────────────────────────────────────────────────────

    def extract_phone_list(
        self,
        df:           pd.DataFrame,
        column:       str,
        country_code: str = "92",
        start_idx:    int = 0,
        end_idx:      int = -1,
    ) -> tuple[list[dict], list[str]]:
        """
        Extract, validate, deduplicate, and return phone numbers from a column.

        Each valid entry is returned as a dict:
            {"phone": "923001234567", "row": {"Name": "Ali", ...}}
        The "row" dict contains all other columns for message personalisation
        (e.g. replacing {name} with the person's name).

        Args:
            df:           The loaded DataFrame.
            column:       Name of the column containing phone numbers.
            country_code: Default country code to prepend if missing.
            start_idx:    First row index to process (0-based).
            end_idx:      Last row index (exclusive). Pass -1 to process all.

        Returns:
            (valid_entries, invalid_raws)
        """
        if column not in df.columns:
            raise ValueError(f"Column '{column}' not found in the dataset.")

        # Slice the requested range
        subset = df.iloc[start_idx:] if end_idx == -1 else df.iloc[start_idx:end_idx]

        valid_entries: list[dict] = []
        invalid_raws:  list[str]  = []
        seen_phones:   set[str]   = set()

        # itertuples() is significantly faster than iterrows() for large files
        col_names = list(subset.columns)

        for row_tuple in subset.itertuples(index=False):
            row_dict = dict(zip(col_names, row_tuple))
            raw = str(row_dict.get(column, ""))

            cleaned = clean_phone_number(raw, country_code)

            if cleaned and cleaned not in seen_phones:
                seen_phones.add(cleaned)
                # Build personalisation context (everything except the phone col)
                context = {k: v for k, v in row_dict.items() if k != column}
                valid_entries.append({"phone": cleaned, "row": context})

            elif not cleaned:
                invalid_raws.append(raw)
            # else: silent skip for exact duplicates

        return valid_entries, invalid_raws
