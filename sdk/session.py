import datetime
import re
import sys
import os
from .client import VaultClient

class VaultSession:
    """
    CLI-based interactive session manager for human-in-the-loop validation.
    Handles pagination, markdown previews, and voting workflows.
    """
    def __init__(self, client: VaultClient):
        self.client = client

    def _generate_filename(self, query_text: str) -> str:
        """Generates a unique, slugified filename for local report previews."""
        timestamp = datetime.datetime.now().strftime("%m%d_%H%M")
        clean_query = re.sub(r'[^\w\s\u4e00-\u9fa5]', '', query_text)
        slug = clean_query.strip().replace(' ', '_')[:15]
        return f"vault_{timestamp}_{slug}.md"

    def run_interactive(self, query: str):
        """
        Starts the CLI interactive loop.
        Returns: (Selected Record or None, Boolean indicating if Agent execution is required)
        """
        records = self.client.search(query)
        if not records:
            print("❌ No matching records found in Vault.")
            return None, True

        current_page = 0
        page_size = 10
        
        while True:
            start = current_page * page_size
            items = records[start : start + page_size]
            total_p = (len(records) - 1) // page_size + 1

            print(f"\n=== 📚 Vault Search Results ({current_page + 1}/{total_p}) ===")
            for i, r in enumerate(items, start + 1):
                print(f"[{i}] (Sim: {r['similarity']:.4f} | 👍{r['upvote_count']} 👎{r['downvote_count']}) {r['query_text']}")
            
            cmd = input("\n[ID] Preview | [N/P] Paginate | [A] Trigger Agent | [Q] Exit: ").strip().lower()

            if cmd == 'a': return None, True
            if cmd == 'q': sys.exit()
            if cmd == 'n' and current_page < total_p - 1: current_page += 1; continue
            if cmd == 'p' and current_page > 0: current_page -= 1; continue
            
            if cmd.isdigit():
                idx = int(cmd) - 1
                if 0 <= idx < len(records):
                    selected = records[idx]
                    fname = self._generate_filename(selected['query_text'])
                    self._write_preview(selected, fname)
                    print(f"📄 Preview file generated: {fname}")
                    
                    choice = input("\n💡 Content sufficiency? [Y] Satisfactory | [N] Insufficient (Vote & Reselect) | [R] Return | [A] Trigger Agent: ").lower()
                    if choice == 'y':
                        email = input("📧 Your Email (Optional): ") or None
                        self.client.vote(selected['id'], "upvote", email)
                        return selected, False
                    if choice == 'n':
                        email = input("📧 Your Email: ") or None
                        reason = input("💬 Disagreement Reason: ") or None
                        self.client.vote(selected['id'], "downvote", email, reason)
                        continue
                    if choice == 'a': return selected, True
        return None, True

    def _write_preview(self, rec: dict, fname: str):
        """Writes record content and community feedback into a formatted Markdown file."""
        details = rec.get('vote_details') or []
        with open(fname, "w", encoding="utf-8") as f:
            # 1. Write the main content
            f.write(f"# Vault Knowledge Preview\n\n{rec['response_content']}\n\n---\n")
            
            # 2. Write the feedback section in a collapsible detail tag
            f.write("<details><summary>🔍 Community Feedback Details</summary>\n\n")
            
            # --- 👍 Upvotes Table ---
            f.write("### 👍 Upvotes\n")
            f.write("| Timestamp | Voter | Status |\n| :--- | :--- | :--- |\n")
            upvotes = [v for v in details if v['type'] == 'upvote']
            if upvotes:
                for d in upvotes:
                    f.write(f"| {d['time']} | {d['email'] or 'Anonymous'} | Verified ✅ |\n")
            else:
                f.write("| - | No upvotes yet | - |\n")
            
            f.write("\n---\n")

            # --- 👎 Disputes (Downvotes) Table ---
            f.write("### 👎 Disputes\n")
            f.write("| Timestamp | Voter | Reason for Downvote |\n| :--- | :--- | :--- |\n")
            downvotes = [v for v in details if v['type'] == 'downvote']
            if downvotes:
                for d in downvotes:
                    f.write(f"| {d['time']} | {d['email'] or 'Anonymous'} | {d['reason']} |\n")
            else:
                f.write("| - | No disputes recorded | - |\n")
            
            f.write("\n</details>")