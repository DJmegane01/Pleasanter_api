import requests
import json

class PleasanterApi:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.api_key = api_key



    def get_items(self, site_id, status_list=None):
        """
        Pleasanterのレコードを取得する。
        :param int site_id: 取得対象のサイトID
        :param list[str] status_list: フィルタするステータス番号のリスト
        :return: レコードの辞書リスト
        :rtype: list[dict]
        """
        url = f"{self.base_url}/{site_id}/get"

        # Status フィルタを JSON 文字列に変換
        status_json = json.dumps(status_list) if status_list else None

        payload = {
            "ApiVersion": 1.1,
            "ApiKey": self.api_key,
            "View": {
                "ColumnFilterHash": {},
                "ColumnSorterHash": {
                    "DateA": "asc"
                }
            }
        }

        if status_json:
            payload["View"]["ColumnFilterHash"]["Status"] = status_json

        response = requests.post(url, json=payload)
        data = response.json()

        if data.get("StatusCode") != 200:
            return {"error": data}

        #検索結果を返す
        return data["Response"]["Data"]
    
    
    
    def create_item(self, site_id, item):
        """
        Pleasanter にレコードを新規作成する。

        :param site_id: サイトID
        :type site_id: int
        :param item: 作成するレコードのJSON
        :type item: dict
        :return: APIレスポンス
        :rtype: dict
        """
        url = f"{self.base_url}/{site_id}/create"
        payload = {
            "ApiVersion": 1.1,
            "ApiKey": self.api_key,
            **item
        }
        
        return requests.post(url, json=payload).json()
    
    def upsert_item(self, site_id, keys, item):
            """
            Pleasanter にレコードを新規作成または更新する。
            
            :param site_id: サイトID
            :type site_id: int
            :param keys: 作成または更新のキーとなる項目名
            :type keys: str
            :param item: 作成または更新するレコードのJSON
            :type item: dict
            :return: APIレスポンス
            :rtype: dict
            """
            url = f"{self.base_url}/{site_id}/upsert"
            payload = {
                "ApiVersion": 1.1,
                "ApiKey": self.api_key,
                "Keys":[keys],
                **item
            }
            
            return requests.post(url, json=payload).json()
    
    
    def ping_to_pleasanter_item(self,ping_result: dict):
        host = ping_result["host"]

        return {
            "Title": ping_result["machine_name"],
            "ClassHash": {
                "ClassA": host
            },
            "DescriptionHash": {
                "DescriptionA": ping_result["raw_output"]
            },
            "NumHash": {
                "NumA": ping_result["rtt_ms"] if ping_result["rtt_ms"] else 0.0
            },
            "CheckHash": {
                "CheckA": ping_result["success"]
            }
        }



    
    def sync_from_csv(self, site_id: int, csv_path: str):
        """
        指定したCSVの内容とPleasanterサイト内のレコードを同期する。

        CSVのカラム名は Pleasanter の項目名（ClassA, DescriptionA, NumA, DateA, CheckA, Status など）
        と一致している前提で、カラム名を自動判別して JSON を構築する。

        :param site_id: 同期対象のサイトID
        :type site_id: int
        :param csv_path: 読み込むCSVファイルのパス
        :type csv_path: str
        :return: 同期結果（作成・更新件数）
        :rtype: dict
        """
        import csv

        # --- CSV 読み込み ---
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            csv_rows = list(reader)

        # --- Pleasanter の既存レコード取得 ---
        ple_items = self.get_items(site_id)

        # ClassA をキーにした辞書化
        ple_dict = {item["ClassHash"]["ClassA"]: item for item in ple_items}

        created = 0
        updated = 0

        # --- 同期処理 ---
        for row in csv_rows:
            class_a = row.get("ClassA")
            if not class_a:
                continue  # ClassA が無い行は同期対象外

            # JSON 自動生成
            item_json = {}

            # ハッシュ系の初期化
            class_hash = {}
            description_hash = {}
            num_hash = {}
            date_hash = {}
            check_hash = {}

            for col, val in row.items():
                if val is None or val == "":
                    continue

                col = col.strip()  # 前後の空白除去

                # ClassHash
                if col.startswith("Class"):
                    class_hash[col] = val

                # DescriptionHash
                elif col.startswith("Description"):
                    description_hash[col] = val

                # NumHash（数値）
                elif col.startswith("Num"):
                    try:
                        num_hash[col] = float(val)
                    except ValueError:
                        num_hash[col] = 0.0

                # DateHash（YYYY-MM-DD）
                elif col.startswith("Date"):
                    date_hash[col] = val

                # CheckHash（true/false）
                elif col.startswith("Check"):
                    check_hash[col] = val.lower() in ("true", "1", "yes")

                # Status（整数）
                elif col == "Status":
                    item_json["Status"] = int(val)
                    
            # ハッシュを item_json に追加
            if class_hash:
                item_json["ClassHash"] = class_hash
            if description_hash:
                item_json["DescriptionHash"] = description_hash
            if num_hash:
                item_json["NumHash"] = num_hash
            if date_hash:
                item_json["DateHash"] = date_hash
            if check_hash:
                item_json["CheckHash"] = check_hash

            title_val = row.get("Title")
            if title_val:
                item_json["Title"] = title_val
            else:
                # Title が空なら ClassA をタイトルにする
                item_json["Title"] = class_a

                
            # JSON が空なら作成しない
            if not item_json:
                print(f"警告: JSON が空のため作成をスキップしました（ClassA={class_a}）")
                continue
            
            print("=== JSON 出力 ===")
            print(json.dumps(item_json, ensure_ascii=False, indent=2))
            print("=================")

            # --- 更新 or 作成 ---
            if class_a in ple_dict:
                # 更新
                result_id = ple_dict[class_a]["ResultId"]
                self.update_item(site_id, result_id, item_json)
                updated += 1
            else:
                # 新規作成
                self.create_item(site_id, item_json)
                created += 1

        return {
            "created": created,
            "updated": updated
        }

