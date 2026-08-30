from pleasanter_api import PleasanterApi
util = __import__('util')

client = PleasanterApi(
    
)

# result = client.sync_from_csv(6, r"C:\Users\jauml\OneDrive\デスクトップ\wk\import.csv")

# print("Sync Result:")
# print("Created:", result["created"])
# print("Updated:", result["updated"])

items = client.get_items(74, ["100", "200"])

for item in items:
    print("---- Record ----")
    print("ResultId:", item["ResultId"])
    print("Title:", item["ItemTitle"])
    print("Status:", item["Status"])
    print("ClassA:", item["ClassHash"].get("ClassA"))
    print("ClassB:", item["ClassHash"].get("ClassB"))
    print("ClassC:", item["ClassHash"].get("ClassC"))
    print("DescriptionA:", item["DescriptionHash"].get("DescriptionA"))
    print("UpdatedTime:", item["UpdatedTime"])
    print()
    
    strIpAdd = item["ClassHash"].get("ClassC")
    strMachineName = item["ClassHash"].get("ClassA")
    dctResult = util.ping_info(strIpAdd, strMachineName)
    client.upsert_item(76, "ClassA",client.ping_to_pleasanter_item(dctResult))
    