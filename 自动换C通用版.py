import pyautogui
import time
import requests
import json
from urllib.parse import quote
import tkinter as tk
from tkinter import messagebox, scrolledtext
import threading
import keyboard
from collections import defaultdict
from datetime import datetime
pyautogui.PAUSE = 0
def click_grid_cell(x, y, tabIndex, stash_size="大仓", stash_area=None):
    """
    点击仓库格子
    :param x: 格子横坐标
    :param y: 格子纵坐标
    :param tabIndex: 仓库标签页索引
    :param stash_size: 仓库大小模式 ("大仓" 或 "小仓")
    :param stash_area: 自定义仓库区域坐标 (可选)
    """
    screen_width, screen_height = pyautogui.size()
    if stash_area is None:
        base_left, base_top, base_right, base_bottom = 20, 200, 800, 980
        scale_x = screen_width / 2560
        scale_y = screen_height / 1440
        left_x = int(base_left * scale_x)
        top_y = int(base_top * scale_y)
        right_x = int(base_right * scale_x)
        bottom_y = int(base_bottom * scale_y)
    else:
        left_x, top_y, right_x, bottom_y = stash_area
    # 根据仓库大小模式设置网格尺寸
    if stash_size == "大仓":
        cols, rows = 24, 24
    else:  # 小仓模式
        cols, rows = 12, 12
    # 导航到指定仓库标签页
    for _ in range(max(10,tabIndex)):
        pyautogui.press('left')
    for _ in range(tabIndex):
        pyautogui.press('right')
        time.sleep(0.05)
    # 计算格子中心位置
    cell_width = (right_x - left_x) / cols
    cell_height = (bottom_y - top_y) / rows
    center_x = left_x + cell_width * (x + 0.5)
    center_y = top_y + cell_height * (y + 0.5)
    # 执行点击操作
    pyautogui.moveTo(center_x, center_y, duration=0.05)
    time.sleep(0.05)
    pyautogui.keyDown('ctrl')
    time.sleep(0.05)
    pyautogui.click()
    time.sleep(0.05)
    pyautogui.keyUp('ctrl')


def load_base_data(base_json_path):
    with open(base_json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def find_category_by_baseType(base_data, base_type, special_categories):
    for category1, category2_dict in base_data.items():
        for category2, items in category2_dict.items():
            if base_type in items:
                return category2 if category2 in special_categories else category1
    return None


def get_items_international(name, tab_indices, league, is_guild_stash, cookie):
    base_data = load_base_data('./base_in.json')
    special_categories = {'Gloves', 'Boots', 'Body Armours', 'Helmets', 'Amulets', 'Rings', 'Belts'}
    all_filtered_items = []

    base_url = "https://www.pathofexile.com/character-window/get-stash-items"
    if is_guild_stash:
        base_url = "https://www.pathofexile.com/character-window/get-guild-stash-items"

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36',
        'Referer': 'https://www.pathofexile.com/',
    }

    cookies = {'POESESSID': cookie['POESESSID']}

    for tab_index in tab_indices:
        params = {
            'accountName': name,
            'realm': 'pc',
            'league': league,
            'tabs': 0,
            'tabIndex': tab_index
        }
        try:
            response = requests.get(
                base_url,
                headers=headers,
                cookies=cookies,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            print(f"API请求失败: {e}")
            continue
        items_data = data.get("items", [])
        for item in items_data:
            rarity = item.get('rarity')
            ilvl = item.get('ilvl', 0)
            base_type = item.get('baseType')
            filtered_item = {
                'w': item.get('w'),
                'h': item.get('h'),
                'name': item.get('name', ''),
                'baseType': base_type,
                'rarity': rarity,
                'ilvl': ilvl,
                'x': item.get('x'),
                'y': item.get('y')
            }
            filtered_item['tabIndex'] = tab_index
            category = find_category_by_baseType(base_data, base_type, special_categories)
            if category:
                filtered_item['category'] = category
            all_filtered_items.append(filtered_item)
    return all_filtered_items


def get_items_china(name, tab_indices, league, is_guild_stash, cookie):
    base_data = load_base_data('./base.json')
    special_categories = {'手套', '鞋子', '胸甲', '头部', '项链', '戒指', '腰带'}
    all_filtered_items = []
    encoded_name = quote(name, 'utf-8')
    for i in tab_indices:
        if is_guild_stash:
            url = f'https://poe.game.qq.com/character-window/get-guild-stash-items?accountName={encoded_name}&realm=pc&league={league}&tabIndex={i}'
        else:
            url = f'https://poe.game.qq.com/character-window/get-stash-items?accountName={encoded_name}&realm=pc&league={league}&tabIndex={i}'
        try:
            response = requests.get(url, cookies=cookie)
            data = response.json()
        except Exception as e:
            print(f"请求失败或数据解析错误: {e}")
            continue
        items_data = data.get("items", [])
        for item in items_data:
            rarity = item.get('rarity')
            ilvl = item.get('ilvl', 0)
            if rarity != 'Rare':
                continue
            filtered_item = {key: item.get(key) for key in ['w', 'h', 'name', 'baseType', 'rarity', 'ilvl', 'x', 'y']}
            filtered_item['tabIndex'] = i
            base_type = filtered_item.get('baseType')
            category = find_category_by_baseType(base_data, base_type, special_categories)
            if category:
                filtered_item['category'] = category
            all_filtered_items.append(filtered_item)
    return all_filtered_items


def find_full_sets(items, is_china_server):
    # 分类统计功能增强
    categorized = defaultdict(list)
    rarity_count = defaultdict(int)
    ilvl_stats = defaultdict(list)

    for item in items:
        category = item.get('category')
        if category:
            categorized[category].append(item)
            rarity_count[item['rarity']] += 1
            ilvl_stats[category].append(item['ilvl'])

    # 分类名称映射
    cat_names = {
        True: {  # 国服
            'single_hand': '单手武器',
            'offhands': '副手',
            'two_hand': '双手武器',
            'helmets': '头部',
            'chest': '胸甲',
            'gloves': '手套',
            'boots': '鞋子',
            'belts': '腰带',
            'rings': '戒指',
            'amulets': '项链'
        },
        False: {  # 国际服
            'single_hand': 'One Handed Weapons',
            'offhands': 'Off-hand',
            'two_hand': 'Two Handed Weapons',
            'helmets': 'Helmets',
            'chest': 'Body Armours',
            'gloves': 'Gloves',
            'boots': 'Boots',
            'belts': 'Belts',
            'rings': 'Rings',
            'amulets': 'Amulets'
        }
    }[is_china_server]

    # 获取各部件列表
    components = {
        'single_hand': categorized.get(cat_names['single_hand'], []),
        'offhands': categorized.get(cat_names['offhands'], []),
        'two_hand': categorized.get(cat_names['two_hand'], []),
        'helmets': categorized.get(cat_names['helmets'], []),
        'chest': categorized.get(cat_names['chest'], []),
        'gloves': categorized.get(cat_names['gloves'], []),
        'boots': categorized.get(cat_names['boots'], []),
        'belts': categorized.get(cat_names['belts'], []),
        'rings': categorized.get(cat_names['rings'], []),
        'amulets': categorized.get(cat_names['amulets'], [])
    }

    # 计算最大可能套装数
    max_sets = min(
        len(components['helmets']),
        len(components['chest']),
        len(components['gloves']),
        len(components['boots']),
        len(components['belts']),
        len(components['rings']) // 2,
        len(components['amulets']),
        (len(components['single_hand']) + len(components['offhands']) + len(components['two_hand'])) // 2
    )

    # 增强的统计信息
    stats = {
        'rarity_distribution': dict(rarity_count),
        'ilvl_average': {cat: sum(ilvls) / len(ilvls) if ilvls else 0 for cat, ilvls in ilvl_stats.items()},
        'component_counts': {cat: len(items) for cat, items in components.items()},
        'max_possible_sets': max_sets
    }
    print(stats)
    # 智能短缺分析
    deficiency = []
    required = {
        'helmets': 1,
        'chest': 1,
        'gloves': 1,
        'boots': 1,
        'belts': 1,
        'rings': 2,
        'amulets': 1,
        'weapons': 2  # 2单手或1双手
    }

    for part, need in required.items():
        if part == 'weapons':
            have = len(components['single_hand']) + len(components['offhands']) + len(components['two_hand'])
            if have < max_sets * need:
                deficiency.append(f"武器不足 ({have}/{max_sets * need})")
        else:
            have = len(components[part])
            if have < max_sets * need:
                deficiency.append(f"{cat_names[part]}不足 ({have}/{max_sets * need})")

    # 原有套装组装逻辑
    set_index = 1
    all_sets_positions = []
    single_hand = components['single_hand'].copy()
    offhands = components['offhands'].copy()
    two_hand = components['two_hand'].copy()
    helmets = components['helmets'].copy()
    chest = components['chest'].copy()
    gloves = components['gloves'].copy()
    boots = components['boots'].copy()
    belts = components['belts'].copy()
    rings = components['rings'].copy()
    amulets = components['amulets'].copy()
    while True:
        # 武器组合逻辑
        if len(single_hand) >= 2:
            weapon_pair = [single_hand.pop(), single_hand.pop()]
        elif len(single_hand) >= 1 and len(offhands) >= 1:
            weapon_pair = [single_hand.pop(), offhands.pop()]
        elif len(two_hand) >= 1:
            weapon_pair = [two_hand.pop()]
        else:
            break

        # 检查是否有足够的其他部件
        if not (helmets and chest and gloves and boots and belts and len(rings) >= 2 and amulets):
            break

        # 组装完整套装
        set_items = weapon_pair + [
            helmets.pop(), chest.pop(), gloves.pop(), boots.pop(),
            belts.pop(), rings.pop(), rings.pop(), amulets.pop()
        ]

        # 记录套装位置信息
        set_positions = []
        for item in set_items:
            set_positions.append({
                'tabIndex': item['tabIndex'],
                'x': item['x'],
                'y': item['y'],
                'name': item.get('name', item.get('baseType', '未知')),
                'category': item.get('category', '未知')
            })

        all_sets_positions.append({f"套装{set_index}": set_positions})
        set_index += 1
    # 更新实际组装数量
    stats['actual_sets'] = len(all_sets_positions)
    return {
        'sets': all_sets_positions,
        'stats': stats,
        'warnings': deficiency,
        'metadata': {
            'total_items': len(items),
            'unique_items': len([i for i in items if i['rarity'] == 'Unique']),
            'timestamp': datetime.now().isoformat()
        }
    }


class PoeStashApp:
    def __init__(self, root):
        self.root = root
        root.title("POE 仓库套装取出助手 (国际服/国服)")
        root.geometry("900x750")  # 增加高度以容纳更多选项
        root.resizable(False, False)
        # 主布局
        main_frame = tk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 输入区
        input_frame = tk.Frame(main_frame)
        input_frame.grid(row=0, column=0, sticky='nw', padx=10, pady=10)

        # 输出区
        output_frame = tk.Frame(main_frame)
        output_frame.grid(row=0, column=1, sticky='nsew', padx=(10, 20), pady=10)

        # 底部状态区
        bottom_frame = tk.Frame(root)
        bottom_frame.pack(fill=tk.X, padx=10, pady=5)

        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        # 输入组件
        def add_labeled_entry(label_text, default=""):
            tk.Label(input_frame, text=label_text).pack(anchor='w')
            entry = tk.Entry(input_frame, width=30)
            entry.pack(pady=2)
            entry.insert(0, default)
            return entry

        # 服务器选择
        tk.Label(input_frame, text="服务器:").pack(anchor='w')
        self.server_type = tk.StringVar(value="China")
        server_frame = tk.Frame(input_frame)
        server_frame.pack(anchor='w', pady=2)
        tk.Radiobutton(server_frame, text="国服", variable=self.server_type, value="China",
                       command=self.update_input_fields).pack(side=tk.LEFT)
        tk.Radiobutton(server_frame, text="国际服", variable=self.server_type, value="International",
                       command=self.update_input_fields).pack(side=tk.LEFT)

        # 仓库类型选择
        tk.Label(input_frame, text="仓库类型:").pack(anchor='w')
        self.stash_type = tk.StringVar(value="个人仓库")
        type_frame = tk.Frame(input_frame)
        type_frame.pack(anchor='w', pady=2)
        tk.Radiobutton(type_frame, text="个人仓库", variable=self.stash_type, value="个人仓库").pack(side=tk.LEFT)
        tk.Radiobutton(type_frame, text="工会仓库", variable=self.stash_type, value="工会仓库").pack(side=tk.LEFT)

        # 仓库大小选择 (新增)
        tk.Label(input_frame, text="仓库大小:").pack(anchor='w', pady=(5, 0))
        self.stash_size = tk.StringVar(value="大仓")
        size_frame = tk.Frame(input_frame)
        size_frame.pack(anchor='w', pady=2)
        tk.Radiobutton(size_frame, text="大仓 (24x24)", variable=self.stash_size, value="大仓").pack(side=tk.LEFT)
        tk.Radiobutton(size_frame, text="小仓 (12x12)", variable=self.stash_size, value="小仓").pack(side=tk.LEFT)

        # 公共输入字段
        self.league_entry = add_labeled_entry("赛季名称:", "S26赛季（独狼）")
        self.name_entry = add_labeled_entry("账号名称:")
        self.tabs_entry = add_labeled_entry("仓库页码(逗号分隔):", "0")
        self.start_index_entry = add_labeled_entry("从第几套开始(默认0):", "0")

        # 国服特有输入字段
        self.p_uin_label = tk.Label(input_frame, text="Cookie p_uin:")
        self.p_uin_label.pack(anchor='w')
        self.p_uin_entry = tk.Entry(input_frame, width=30)
        self.p_uin_entry.pack(pady=2)

        # 国际服特有输入字段
        self.poesessid_label = tk.Label(input_frame, text="Cookie POESESSID:")
        self.poesessid_label.pack(anchor='w')
        self.poesessid_entry = tk.Entry(input_frame, width=30)
        self.poesessid_entry.pack(pady=2)

        # 初始状态设置
        self.update_input_fields()

        # 按钮
        button_frame = tk.Frame(input_frame)
        button_frame.pack(pady=10)
        self.load_button = tk.Button(button_frame, text="加载套装", width=12, command=self.load_sets)
        self.load_button.pack(side=tk.LEFT, padx=5)
        self.jump_button = tk.Button(button_frame, text="跳转到套装", width=12, command=self.jump_to_set)
        self.jump_button.pack(side=tk.LEFT, padx=5)
        self.stats_button = tk.Button(button_frame, text="查看统计", width=12, command=self.show_stats)
        self.stats_button.pack(side=tk.LEFT, padx=5)

        # 输出组件
        self.result_text = scrolledtext.ScrolledText(output_frame, height=35, width=70)
        self.result_text.pack(fill=tk.BOTH, expand=True)

        # 底部组件
        self.status_label = tk.Label(bottom_frame, text="等待加载...", anchor='w')
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.help_button = tk.Button(bottom_frame, text="说明", width=10, command=self.show_help)
        self.help_button.pack(side=tk.RIGHT)

        # 套装数据
        self.all_sets = []
        self.current_set_index = 0
        self.started = False
        self.last_stats = None

        # 注册热键
        keyboard.add_hotkey('F1', self.take_next_set)

    def update_input_fields(self):
        """根据服务器类型更新输入字段"""
        # 所有服务器都需要POESESSID
        self.poesessid_label.pack(anchor='w')
        self.poesessid_entry.pack(pady=2)

        # 只有国服需要p_uin
        if self.server_type.get() == "China":
            self.p_uin_label.pack(anchor='w')
            self.p_uin_entry.pack(pady=2)
        else:
            self.p_uin_label.pack_forget()
            self.p_uin_entry.pack_forget()

    def load_sets(self):
        league = self.league_entry.get().strip()
        name = self.name_entry.get().strip()
        tab_str = self.tabs_entry.get().strip()
        start_index_str = self.start_index_entry.get().strip()
        is_china = self.server_type.get() == "China"
        is_guild = self.stash_type.get() == "工会仓库"

        # 验证必填字段
        if not league or not name or not tab_str:
            messagebox.showerror("错误", "请填写所有必填字段！")
            return
        try:
            tab_indices = [int(x.strip()) for x in tab_str.split(',') if x.strip().isdigit()]
        except:
            messagebox.showerror("错误", "仓库页码格式错误，请使用逗号分隔的数字")
            return

        try:
            self.current_set_index = int(start_index_str)
        except:
            messagebox.showerror("错误", "起始套装索引必须是整数")
            return

        # 根据服务器类型准备cookie
        poesessid = self.poesessid_entry.get().strip()
        if not poesessid:
            messagebox.showerror("错误", "请填写POESESSID！")
            return

        if is_china:
            p_uin = self.p_uin_entry.get().strip()
            if not p_uin:
                messagebox.showerror("错误", "请填写国服p_uin！")
                return
            cookie = {'p_uin': p_uin, 'POESESSID': poesessid}
        else:
            cookie = {'POESESSID': poesessid}

        self.status_label.config(text="正在获取数据，请稍候...")
        self.result_text.delete("1.0", tk.END)
        self.all_sets = []
        self.started = False

        def task():
            try:
                # 根据服务器类型调用不同的API函数
                if is_china:
                    items = get_items_china(name, tab_indices, league, is_guild, cookie)
                else:
                    items = get_items_international(name, tab_indices, league, is_guild, cookie)

                result = find_full_sets(items, is_china)
                self.all_sets = result['sets']
                self.last_stats = result['stats']

                # 显示结果
                self.result_text.delete("1.0", tk.END)
                if not result['sets']:
                    self.result_text.insert(tk.END, "⚠️ 没有找到完整的套装！\n\n")
                else:
                    self.result_text.insert(tk.END, f"🎉 找到 {len(result['sets'])} 套完整装备\n\n")

                # 显示基础统计
                self.result_text.insert(tk.END, "=== 基础统计 ===\n")
                self.result_text.insert(tk.END, f"总物品数: {result['metadata']['total_items']}\n")
                self.result_text.insert(tk.END, f"独特物品: {result['metadata']['unique_items']}\n")
                self.result_text.insert(tk.END, f"理论最大套装数: {result['stats']['max_possible_sets']}\n")
                self.result_text.insert(tk.END, f"实际组装套装数: {result['stats']['actual_sets']}\n\n")

                # 显示稀有度分布
                self.result_text.insert(tk.END, "=== 稀有度分布 ===\n")
                for rarity, count in result['stats']['rarity_distribution'].items():
                    self.result_text.insert(tk.END, f"{rarity}: {count}\n")
                self.result_text.insert(tk.END, "\n")

                # 显示物品等级
                self.result_text.insert(tk.END, "=== 平均物品等级 ===\n")
                for cat, avg in result['stats']['ilvl_average'].items():
                    self.result_text.insert(tk.END, f"{cat}: {avg:.1f}\n")
                self.result_text.insert(tk.END, "\n")

                # 显示警告信息
                if result['warnings']:
                    self.result_text.insert(tk.END, "⚠️ 短缺提醒:\n")
                    for warning in result['warnings']:
                        self.result_text.insert(tk.END, f"- {warning}\n")
                    self.result_text.insert(tk.END, "\n")

                # 显示套装详情
                if result['sets']:
                    self.result_text.insert(tk.END, "=== 套装详情 ===\n")
                    for idx, s in enumerate(result['sets'], 1):
                        for set_name, positions in s.items():
                            self.result_text.insert(tk.END, f"{set_name}:\n")
                            for item in positions:
                                self.result_text.insert(tk.END,
                                                        f"  - {item['name']} ({item['category']}) [仓库页: {item['tabIndex']}, 位置: {item['x']},{item['y']})\n")
                            self.result_text.insert(tk.END, "\n")

                self.status_label.config(text=f"套装加载完成，按F1开始提取 (共{len(result['sets'])}套)")

            except Exception as e:
                self.status_label.config(text="数据加载失败")
                messagebox.showerror("错误", f"加载套装失败: {str(e)}")

        threading.Thread(target=task).start()

    def show_stats(self):
        if not self.last_stats:
            messagebox.showinfo("统计信息", "请先加载套装数据")
            return

        stats_window = tk.Toplevel(self.root)
        stats_window.title("详细统计信息")
        stats_window.geometry("500x400")

        text = scrolledtext.ScrolledText(stats_window, wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True)

        text.insert(tk.END, "=== 详细部件统计 ===\n\n")
        text.insert(tk.END, "武器:\n")
        text.insert(tk.END,
                    f"  单手武器: {self.last_stats['component_counts'].get('单手武器', self.last_stats['component_counts'].get('single_hand', 0))}\n")
        text.insert(tk.END,
                    f"  副手: {self.last_stats['component_counts'].get('副手', self.last_stats['component_counts'].get('offhands', 0))}\n")
        text.insert(tk.END,
                    f"  双手武器: {self.last_stats['component_counts'].get('双手武器', self.last_stats['component_counts'].get('two_hand', 0))}\n")

        text.insert(tk.END, "防具:\n")
        text.insert(tk.END,
                    f"  头盔: {self.last_stats['component_counts'].get('头部', self.last_stats['component_counts'].get('helmets', 0))}\n")
        text.insert(tk.END,
                    f"  胸甲: {self.last_stats['component_counts'].get('胸甲', self.last_stats['component_counts'].get('chest', 0))}\n")
        text.insert(tk.END,
                    f"  手套: {self.last_stats['component_counts'].get('手套', self.last_stats['component_counts'].get('gloves', 0))}\n")
        text.insert(tk.END,
                    f"  鞋子: {self.last_stats['component_counts'].get('鞋子', self.last_stats['component_counts'].get('boots', 0))}\n")
        text.insert(tk.END,
                    f"  腰带: {self.last_stats['component_counts'].get('腰带', self.last_stats['component_counts'].get('belts', 0))}\n\n")

        text.insert(tk.END, "饰品:\n")
        text.insert(tk.END,
                    f"  戒指: {self.last_stats['component_counts'].get('戒指', self.last_stats['component_counts'].get('rings', 0))}\n")
        text.insert(tk.END,
                    f"  项链: {self.last_stats['component_counts'].get('项链', self.last_stats['component_counts'].get('amulets', 0))}\n\n")

        text.insert(tk.END, "套装统计:\n")
        text.insert(tk.END, f"  理论最大套装数: {self.last_stats['max_possible_sets']}\n")
        text.insert(tk.END, f"  实际组装套装数: {self.last_stats['actual_sets']}\n")

        text.config(state=tk.DISABLED)

    def take_next_set(self):
        if not self.all_sets:
            self.status_label.config(text="请先加载套装数据")
            return

        if self.current_set_index >= len(self.all_sets):
            self.status_label.config(text="✅ 所有套装已提取完毕")
            try:
                import winsound
                winsound.Beep(1000, 500)
                winsound.Beep(1500, 300)
            except:
                pass
            messagebox.showinfo("操作完成", "所有混沌石配方套装已提取完成！\n\n请整理背包后继续游戏~")
            self.started = False
            return

        if not self.started:
            try:
                start_index_str = self.start_index_entry.get().strip()
                self.current_set_index = int(start_index_str)
            except:
                self.current_set_index = 0
            self.started = True

        set_positions_dict = self.all_sets[self.current_set_index]
        set_name, positions = next(iter(set_positions_dict.items()))

        # 获取当前选择的仓库大小模式
        stash_size = self.stash_size.get()

        for item in positions:
            # 传递仓库大小模式给点击函数
            click_grid_cell(item['x'], item['y'], item['tabIndex'], stash_size)
            time.sleep(0.2)

        self.status_label.config(text=f"已提取 {set_name}, 按F1提取下一套 (模式: {stash_size})")
        self.current_set_index += 1

    def jump_to_set(self):
        if not self.all_sets:
            self.status_label.config(text="请先加载套装数据")
            return

        try:
            target_index = int(self.start_index_entry.get().strip())
            if 0 <= target_index < len(self.all_sets):
                self.current_set_index = target_index
                self.started = True
                messagebox.showinfo("成功", f"已跳转到第{target_index + 1}套")
                self.status_label.config(text=f"当前第{target_index + 1}套，按F1开始提取")
            else:
                messagebox.showerror("错误", "索引超出范围")
        except:
            messagebox.showerror("错误", "请输入有效的整数索引")

    def show_help(self):
        help_window = tk.Toplevel(self.root)
        help_window.title("使用说明")
        help_text = tk.Text(help_window, wrap=tk.WORD, width=70, height=25)
        help_text.pack(padx=10, pady=10)

        import textwrap

        help_content = textwrap.dedent("""\
        【POE 自动换C使用说明】
        联系方式：lyh137544@gmail.com
        本插件完全免费你不应该通过任何付费方式获得它
        本插件基础原理：
            -网页发申请获得仓库信息
            -通过仓库信息筛选混沌套装物品
            -通过混沌套装的仓库信息获得其仓库坐标
            -使用软件模拟点击操作拿取混沌套装
        默认延迟是50ms，有一定的可能会因为延迟没拿到东西
        如果没拿全建议直接跳过这一套拿下一套
        另外虽然我做了但是不推荐用国际服工会仓库模式
        因为延迟太高了！
        1. 功能概述:
           - 支持国际服和国服两种模式
           - 可从个人仓库或公会仓库提取装备
           - 支持大仓(24x24)和小仓(12x12)模式
           - 自动识别混沌石配方套装
           - 按F1键快速提取套装
           - 提供详细的部件统计和短缺分析

        2. 使用步骤:
           2.1 选择服务器类型(国服/国际服)
           2.2 选择仓库类型(个人/公会)和大小(大仓/小仓)
           2.3 填写相应服务器的账号信息和cookie
           2.4 输入赛季名称和仓库页码
           2.5 点击"加载套装"按钮
           2.6 查看统计信息和套装详情
           2.7 按F1键依次提取套装

        3. 新增功能:
           - 支持大仓和小仓两种仓库尺寸
           - 详细的部件分类统计
           - 物品稀有度分布
           - 平均物品等级
           - 智能短缺提醒
           - 点击"查看统计"获取更详细数据

        4. 注意事项:
           - 国服需要p_uin和POESESSID两个cookie值
           - 国际服只需要POESESSID
           - 确保游戏窗口处于前台
           - 提取时不要移动鼠标
           - 根据实际仓库大小选择正确的模式
        """)

        help_text.insert(tk.END, help_content)
        help_text.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = PoeStashApp(root)
    root.mainloop()
