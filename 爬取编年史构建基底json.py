import requests
from bs4 import BeautifulSoup
import json
import os
import time
from collections import OrderedDict

# 分类映射字典 (一级分类: [二级分类列表])
CATEGORY_MAP = {
    "One Handed Weapons": [
        "Claws", "Daggers", "Wands", "One Hand Swords",
        "Thrusting One Hand Swords", "One Hand Axes",
        "One Hand Maces", "Sceptres", "Rune Daggers"
    ],
    "Two Handed Weapons": [
        "Bows", "Staves", "Two Hand Swords", "Two Hand Axes",
        "Two Hand Maces", "Warstaves", "Fishing Rods"
    ],
    "Off-hand": ["Quivers", "Shields"],
    "Armour": ["Gloves", "Boots", "Body Armours", "Helmets"],
    "Jewellery": ["Amulets", "Rings", "Belts", "Trinkets"]
}


def generate_url(category2):
    """生成对应分类的URL"""
    base_url = "https://poedb.tw/us/"
    # 转换格式：空格→下划线，移除#
    formatted = category2.replace(' ', '_').replace('#', '')
    return f"{base_url}{formatted}#{formatted}Item"


def crawl_category(category2, max_retries=3):
    """爬取指定分类的武器名称（带重试机制）"""
    url = generate_url(category2)
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    proxies = {
        "http": "socks5h://127.0.0.1:7890",
        "https": "socks5h://127.0.0.1:7890"
    }

    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, timeout=20)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            a_tags = soup.find_all('a', class_='whiteitem')

            # 使用OrderedDict保持顺序并去重
            names = OrderedDict()
            for a in a_tags:
                name = a.text.strip()
                if name: names[name] = None

            return list(names.keys())

        except (requests.exceptions.RequestException,
                requests.exceptions.Timeout,
                requests.exceptions.HTTPError) as e:
            print(f"尝试 {attempt + 1}/{max_retries} 失败: {category2} - {str(e)}")
            time.sleep(2)  # 失败后等待
        except Exception as e:
            print(f"解析错误: {category2} - {str(e)}")
            break

    print(f"⚠️ 爬取失败: {category2}")
    return []  # 返回空列表避免中断流程


def update_json(filepath, data):
    """更新JSON文件（增量写入）"""
    # 读取现有数据
    existing = {}
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                existing = json.load(f)
        except:
            pass

    # 深度合并数据
    def merge_dict(d1, d2):
        for k, v in d2.items():
            if k in d1 and isinstance(v, dict):
                merge_dict(d1[k], v)
            else:
                d1[k] = v

    merge_dict(existing, data)

    # 写入文件
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    return existing


def main():
    filepath = "./base_in.json"
    all_data = {}

    for cat1, subcats in CATEGORY_MAP.items():
        all_data.setdefault(cat1, {})

        for cat2 in subcats:
            print(f"\n▶ 开始爬取: {cat1} -> {cat2}")
            weapons = crawl_category(cat2)

            if weapons:
                # 初始化分类结构
                all_data[cat1].setdefault(cat2, {})
                # 添加新武器（跳过已有）
                for w in weapons:
                    if w not in all_data[cat1][cat2]:
                        all_data[cat1][cat2][w] = {}

                print(f"✅ 成功获取 {len(weapons)} 个武器: {cat2}")

            time.sleep(1)  # 请求间延迟

    # 增量更新JSON
    result = update_json(filepath, all_data)
    print(f"\n=======================")
    print(f"全部完成! 总计更新分类: {len(CATEGORY_MAP)} 个")
    print(f"文件已保存至: {os.path.abspath(filepath)}")


if __name__ == "__main__":
    main()
