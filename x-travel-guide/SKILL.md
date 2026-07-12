---
name: x-travel-guide
author: 小木offer
description: This skill should be used when the user wants to generate a travel guide or itinerary. It triggers when the user mentions planning a trip, travel itinerary, 旅游攻略, 行程安排, destination guide, trip planning with specific details like number of people, budget, days, or destination. Use this skill whenever the user asks about travel planning, even if they don't explicitly use the word "guide."
license: MIT @小木offer
---

# Travel Guide Generator

Generate comprehensive, beautifully formatted travel guides as HTML files. The guide includes daily itineraries, essential packing lists, season-specific recommendations, attraction details, and an interactive map — all in a single self-contained HTML file.

## Workflow

### Phase 0: Load Personal Preferences

在开始规划前，检查技能目录下是否存在 `self.md` 文件：

1. 如果存在且内容非空，读取文件内容
2. 用自然语言理解提取关键偏好（交通限制、饮食偏好、活动偏好、住宿要求、健康问题、行程节奏等）
3. 将这些偏好作为"隐性要求"带入后续所有步骤，优先于用户当次输入
4. 在最终输出的 HTML 中，将识别到的偏好摘要显示在「行程概览」区域

**偏好识别与应用示例：**
- 识别到"不能坐飞机"或"怕飞"或"晕机" → Getting There 只推荐高铁/火车/自驾，跳过飞机方案
- 识别到"不吃辣"或"清淡饮食" → 所有餐厅推荐清淡口味，菜品避开辣味
- 识别到"素食" → 餐厅推荐全部选素食友好，菜品推荐素食
- 识别到"有高原反应" → 目的地海拔超过 2000m 时给出预警，或建议换低海拔目的地
- 识别到"喜欢文化体验" → 景点选择优先文化类，减少自然风光类
- 识别到"不爱徒步"或"避免爬山" → 避免安排登山、徒步路线，推荐轻松的平地景点
- 识别到"住宿在市中心" → 住宿建议集中在市中心区域，交通推荐更便捷
- 识别到"不要太赶"或"慢节奏" → 每天安排的景点数量减少，增加休息时间

如果 `self.md` 不存在或为空，正常执行原流程。

### Phase 1: Gather Requirements

Collect the following from the user. Ask for missing information naturally — don't interrogate. If the user is vague (e.g., "plan a trip to Tokyo"), ask the most impactful questions first: **days** and **budget**.

| Input | Examples | Required |
|-------|----------|----------|
| Destination | "Tokyo", "云南大理", "Paris" | Yes |
| Travel dates or season | "July 15-20", "冬天", "next month" | At least season |
| Number of days | 5, 7, 14 | Yes |
| Number of travelers | 2 adults, 1 child (age 5) | Yes |
| Budget | "经济实惠 5000/人", "luxury", "中等" | Yes |
| Interests / style | "历史文化", "food & shopping", "自然风光", "亲子游" | Nice to have |
| Language for output | auto-detect from user's language; ask if ambiguous | Auto |

**Budget tier mapping** (use local currency context):
- **Budget / 经济**: hostels, street food, public transit, free attractions
- **Mid / 中等**: 3-4 star hotels, mix of dining, some taxis, paid attractions
- **Luxury / 豪华**: 5 star hotels, fine dining, private transport, VIP experiences

### Phase 1.5: Detect User Location

Before researching, automatically detect where the user is. This is critical for the "Getting There" transportation comparison.

**Method:**
1. Use `curl -s ipinfo.io/json` for IP geolocation (fast, free, no API key needed for basic info)
2. Extract: city, region, country, approximate lat/lng
3. If IP detection fails or returns vague results, ask the user which city they're departing from
4. Store the departure city for use in Search 6

**Example:**
```
curl -s ipinfo.io/json
→ {"city": "Xi'an", "region": "Shaanxi", "country": "CN", "loc": "34.2583,108.9286"}
→ 出发地: 西安
```

### Phase 2: Research (Search + AI)

Run these searches in parallel. Use the destination AND travel dates/season in queries.

**Search 1 — Weather & Season:**
```
WebSearch: "<destination> <month/season> weather climate what to wear"
```
Extract: temperature range, rainfall, humidity, sunrise/sunset, any extreme weather risks.

**Search 2 — Top Attractions:**
```
WebSearch: "<destination> top attractions must-see sights <season>"
```
Extract: 8-15 attractions with names, types, estimated visit duration, rough cost, and any seasonal notes (e.g., "cherry blossoms peak late March").

**Search 3 — Food & Cuisine (deep research):**
```
WebSearch: "<destination> must-eat food specialties famous restaurants <budget tier>"
WebSearch: "<destination> street food night market local snacks 美食攻略"
WebSearch: "<destination> best breakfast lunch dinner restaurants local cuisine"
```
Extract:
- 5-8 iconic dishes with approximate prices (budget-tier appropriate)
- 3-5 recommended restaurants per meal type (breakfast/lunch/dinner) with rough cost per person
- 2-3 famous food streets or night markets
- 2-3 dessert/snack specialties
- Any dietary considerations (halal, vegetarian availability, common allergens)
- Tipping culture and dining etiquette

**Search 4 — Transportation (deep research):**
```
WebSearch: "<destination> transportation guide how to get around <budget tier>"
WebSearch: "<destination> airport to city center metro bus taxi price"
WebSearch: "<destination> public transit card day pass bike rental"
```
Extract:
- **Getting there:** airport/train station → city center options (metro, bus, taxi, ride-hail) with prices and duration
- **Getting around:** metro/subway system, bus routes, tram, ferry — which apps/cards to use, daily cost estimate
- **Inter-city:** if visiting nearby cities, how to reach them (high-speed rail, bus, car rental)
- **Last-mile:** bike rental, e-scooter, walking feasibility, tuk-tuk/rickshaw availability
- **Ride-hailing:** which apps work locally (Uber, Didi, Grab, Bolt, etc.)
- **Cost estimates:** daily transport budget per person at the chosen tier

**Search 5 — Special Events (if applicable):**
```
WebSearch: "<destination> events festivals <month> <year>"
```
Check if any festivals, holidays, or events overlap with travel dates.

**Search 6 — Inter-City Transportation from User's Location (NEW — ALWAYS RUN):**
Based on the departure city detected in Phase 1.5, run these searches in parallel:

```
WebSearch: "<departure_city>到<destination> 高铁 票价 时刻表 <year>年<month>月"
WebSearch: "<departure_city>到<destination> 飞机票 价格 <year>年<month>月 特价"
WebSearch: "<departure_city>到<destination> 自驾 高速费 过路费 距离 油费 <year>"
WebSearch: "<departure_city>到<destination> 火车票 硬卧 软卧 价格 时长 <year>"
```

For international destinations:
```
WebSearch: "flights from <departure_city> to <destination> <month> <year> price"
WebSearch: "train from <departure_city> to <destination> price duration"
WebSearch: "drive from <departure_city> to <destination> distance toll gas"
```

Extract for each mode:
- **High-speed train (高铁):** departure stations, duration, 2nd/1st class price, notable new routes
- **Regular train (普速):** sleeper prices (硬卧/软卧), duration, best overnight options
- **Flight (飞机):** airlines, flight duration, price range, total door-to-door time (flight + airport transfer + security)
- **Self-drive (自驾):** total distance, highway tolls, estimated fuel cost (based on typical car: 8L/100km, local fuel price), recommended route

Present as a **comparison table** and give a **top recommendation** based on time vs. cost trade-off.

### Phase 3: Generate Itinerary Plan

Based on research results, plan the trip. This is the core of the guide — make it detailed, practical, and enjoyable.

**Attraction Selection:**
- Pick N attractions where N ≈ days × 2.5 (2-3 per day)
- Group by geographic proximity (same neighborhood = same half-day)
- Mix indoor/outdoor to handle weather contingencies
- Balance: one "highlight" per day, supported by smaller stops

**Food Planning (美食规划):**
For EACH day, plan all meals explicitly:
- **Breakfast (早餐):** Recommend a specific restaurant, food stall, or hotel buffet. Include a signature dish and rough cost. Locals' breakfast spots are gold.
- **Lunch (午餐):** Pick a spot near the midday attraction. Note if reservations are needed. Include 1-2 dish recommendations.
- **Dinner (晚餐):** The highlight meal of the day. For multi-day trips, vary cuisine styles (local traditional → modern fusion → seafood → hot pot → Western, etc.)
- **Snacks & Desserts (小吃甜品):** 1-2 spots near walking routes — bubble tea, ice cream, local pastry, fruit stands.
- **Food Streets / Night Markets (美食街/夜市):** Assign at least 2 evenings to food streets or night markets with specific stall recommendations.

Create a **Food Highlights Table** summarizing:
| Dish Name | Type | Where to Try | Approx Cost | Must-Try Rating |
|-----------|------|-------------|-------------|-----------------|
| 沙茶面 | Street Food | 中山路老店 | ¥15-25 | ⭐⭐⭐⭐⭐ |

**Transportation Planning (交通规划):**
For the ENTIRE trip, provide a practical transportation guide:

1. **Arrival & Departure:**
   - Airport/Train Station → Hotel: options (metro line X, bus Y, taxi ~¥Z), best choice highlighted
   - Hotel → Airport/Train Station on last day: same detail

2. **Daily Inter-Attraction Transport:**
   In each day's itinerary, specify how to get from A to B:
   ```
   🚇 Metro Line 1: A Station → B Station (3 stops, ~10 min, ¥3)
   🚌 Bus 22: B → C (5 stops, ~15 min, ¥2)
   🚶 Walk: C → D (800m, ~10 min, pleasant riverside path)
   🚕 Taxi: D → E (~15 min, ~¥25)
   ```

3. **Transport Pass/Card Recommendations:**
   - Which transit card to buy, where to buy it, how much to load
   - Whether a day/week pass makes sense for this itinerary
   - App recommendations (e.g., 高德地图/百度地图 for China, Google Maps/Citymapper for international)

4. **Transport Budget Table:**
   | Item | Cost | Notes |
   |------|------|-------|
   | Airport ↔ City (round trip) | ¥60/person | Metro Line 1 |
   | Daily metro/bus | ¥15/day/person | Transit card |
   | 2 taxi rides | ¥50 total | Rainy day / late night |
   | Bike rental × 2 days | ¥10 | For Huandao Road |

**Daily Structure template (with food & transport integrated):**
```
🏨 8:00  Breakfast at <restaurant name> | 🚶 walk 5 min from hotel | ¥30/人
🚇 8:30  Metro Line X: Hotel → Attraction A | 3 stops, ¥3
📍 9:00  <Attraction A> (2.5 hours) | Ticket ¥60 | Tip: arrive early to avoid queues
🚶 11:30 Walk to Lunch | 500m, 8 min
🍜 12:00 Lunch at <restaurant name> | 招牌菜: <dish> | ¥50/人
🚌 13:30 Bus 22: Lunch → Attraction B | 4 stops, ¥2
📍 14:00 <Attraction B> (2 hours) | Ticket ¥40
🚶 16:00 Walk to Snack Street | 300m
🍢 16:15 <Snack recommendation> | ¥15
🚕 17:30 Taxi to Dinner area | ~¥20, 15 min
🍽️ 18:00 Dinner at <restaurant name> | <signature dishes> | ¥100/人
🌃 20:00 Night activity: <night market / show / bar>
🚇 21:30 Metro back to hotel | Last train 22:30
```

**Budget Allocation:**
- Accommodation: ~30-40% of budget
- Food: ~20-25%
- Attractions/Activities: ~15-20%
- Transportation: ~10-15%
- Buffer: ~5-10% (souvenirs, emergencies)

### Phase 4: Generate Packing List

Combine three layers of packing recommendations. See `references/packing-list.md` for the full categorized list.

**Layer 1 — Universal essentials** (always included):
Documents, toiletries, electronics, first aid, comfortable shoes, weather-appropriate clothing.

**Layer 2 — Season-specific items:**
Based on the destination's weather during travel dates:
- **Hot/Dry (summer, desert):** sunglasses, UV umbrella, high-SPF sunscreen (SPF 50+), cooling wipes, electrolyte packets, wide-brim hat,轻薄长袖 (sun protection)
- **Hot/Humid (tropical, subtropical summer):** quick-dry clothing, anti-chafing balm, waterproof phone case, insect repellent, anti-fungal powder
- **Cold/Winter:** thermal base layers, insulated jacket, gloves, wool socks, lip balm, hand warmers
- **Rainy/Monsoon:** waterproof jacket, waterproof backpack cover, quick-dry everything, ziploc bags for electronics
- **Mild/Spring-Autumn:** light jacket, layers (easy on/off), compact umbrella
- **High altitude:** altitude sickness medication, high-SPF sunscreen (UV is stronger), lip balm, extra hydration

**Layer 3 — Destination-specific items:**
- **Beach destinations:** swimwear, rash guard, reef-safe sunscreen, waterproof bag, flip flops
- **Hiking/Nature:** hiking boots, trekking poles, headlamp, blister kit, bear spray (if applicable)
- **City/Cultural:** modest clothing for temples/churches (cover shoulders/knees), foldable shopping bag, comfortable walking shoes
- **Winter sports:** ski goggles, snow boots, thermal socks, hand/toe warmers

### Phase 5: Generate Map Data

The map uses **高德地图 (Amap)** tiles via Leaflet — the best choice for China destinations:
- **Fast loading** within China (no CDN issues like CartoDB/OSM)
- **Rich detail** for Chinese cities (street names, POIs, transit stations in Chinese)
- **No API key required** for basic road map tiles
- **WGS-84 → GCJ-02 auto-conversion** built into the template (Chinese maps use GCJ-02 datum; coordinates provided in standard WGS-84 are automatically converted for accurate marker placement)

For international destinations, fall back to CartoDB Voyager tiles.

Prepare a JSON array of locations for the map. Each location needs:
```json
{
  "name": "故宫 (Forbidden City)",
  "lat": 39.9163,
  "lng": 116.3972,
  "day": 1,
  "type": "attraction",
  "notes": "Morning visit, ~3 hours",
  "cost": "¥60"
}
```

Valid types: `attraction`, `food`, `restaurant`, `transport`, `hotel`

Include: all attractions, recommended restaurants, hotel area, and transportation hubs. Use known coordinates for famous places; for less famous ones, either:
- Search: `WebSearch: "<place name> <city> coordinates latitude longitude"`
- Run the geocoding script: `python scripts/generate_map.py --places '<json>' --city "<city>"`

**Day color palette** (cartoon-friendly pastels, cycles for more than 10 days):
```javascript
Day 1: #FF6B6B (coral), Day 2: #4ECDC4 (teal), Day 3: #FFE66D (yellow)
Day 4: #A78BFA (lavender), Day 5: #F59E0B (amber), Day 6: #34D399 (mint)
Day 7: #F472B6 (pink), Day 8: #60A5FA (sky blue), Day 9: #FB923C (orange)
Day 10: #A3E635 (lime)
```

### Phase 6: Generate HTML Output

Use the template in `assets/guide-template.html` as the base. The template is a complete, self-contained HTML file with:
- Inline CSS (no external dependencies except Leaflet CDN for the cartoon-style map)
- **Amap (高德) tile-based map** via Leaflet: CartoDB Voyager for international, Amap for China — custom emoji/circle markers with day color palette
- Responsive design (works on mobile, tablet, desktop)
- Print-friendly styles with exact color adjustment
- All sections pre-structured with placeholder markers like `__TITLE__`, `__DATES__`, `__FOOD_TABLE__`, etc.

**Canvas Export Feature:**
The template includes a built-in PNG export functionality:
- A fixed export button appears in the **top-right corner** of the page
- Uses html2canvas library to capture the entire guide (hero + content)
- Exported image is at 2x resolution for high-quality prints
- Button shows status feedback: "生成中..." → "导出成功" / "导出失败"
- Automatically hides the export button in the exported image

**Template placeholder reference:**
| Placeholder | Content to fill |
|-------------|----------------|
| `__LANG__` | `zh-CN`, `en`, `ja`, `ko` |
| `__TITLE__` | `<destination> Travel Guide | <destination> 旅游攻略` |
| `__DESTINATION_NAME__` | Full destination name |
| `__HERO_SUBTITLE__` | Poetic one-line intro (e.g., "5 Days in the Eternal City") |
| `__DATES__` | Travel date range |
| `__PARTY__` | e.g., "2 Adults, 1 Child" |
| `__BUDGET__` | Budget tier + amount |
| `__WEATHER__` | Temperature + conditions emoji |
| `__OVERVIEW_TITLE__` | i18n: "Trip Overview" / "行程概览" |
| `__OVERVIEW_CARDS__` | HTML cards for weather, budget, days, etc. |
| `__FOOD_TITLE__` | i18n: "Food Guide" / "美食指南" |
| `__FOOD_HIGHLIGHTS__` | Food highlight cards (signature dishes) |
| `__FOOD_TABLE__` | Full food recommendation table |
| `__TRANSPORT_TITLE__` | i18n: "Transportation Guide" / "交通指南" |
| `__TRANSPORT_CARDS__` | Transport route cards |
| `__TRANSPORT_TABLE__` | Transport budget table |
| `__GETTING_THERE_TITLE__` | i18n: "Getting There" / "从<departure>出发" — inter-city transport comparison |
| `__GETTING_THERE_CARDS__` | Comparison cards for each mode (高铁/飞机/普速/自驾) |
| `__GETTING_THERE_TABLE__` | Full comparison table with prices, durations, recommendations |
| `__GETTING_THERE_RECOMMENDATION__` | Best route recommendation box with round-trip cost |
| `__PACKING_TITLE__` | i18n: "Packing List" / "必备物品清单" |
| `__PACKING_CARDS__` | Packing category cards (Universal, Season, Destination) |
| `__ITINERARY_TITLE__` | i18n: "Daily Itinerary" / "每日行程" |
| `__DAILY_CARDS__` | One day-card per day with full timeline |
| `__MAP_TITLE__` | i18n: "Map" / "地图导览" |
| `__MAP_CENTER__` | JavaScript: `[lat, lng]` |
| `__MAP_ZOOM__` | JavaScript: integer zoom level |
| `__MAP_MARKERS__` | JavaScript: array of marker objects |
| `__DAY_COLORS__` | JavaScript: `{1: "#FF6B6B", 2: "#4ECDC4", ...}` |
| `__MAP_LEGEND__` | Legend items for each day + food/transport markers |
| `__TIPS_TITLE__` | i18n: "Local Tips" / "当地贴士" |
| `__TIPS_CARDS__` | Tip cards (max 4: weather+events, food+culture, apps+booking, transit pitfalls) |
| `__HIGHLIGHTS_TITLE__` | i18n: "Highlights" / "亮点推荐" |
| `__HIGHLIGHTS_CARDS__` | 5-6 highlight cards: top experiences, best photo spots, best value, hidden gems |
| `__RISKS_TITLE__` | i18n: "Risk Warnings" / "风险提示" |
| `__RISKS_CARDS__` | Risk cards with severity badges (高风险/中风险/低风险): heat, sold-out tickets, traffic, rain, food, scams |
| `__FOOTER_TEXT__` | "Generated by Travel Guide · 祝旅途愉快 🎉 · © @小木offer" |

**README-style output (in addition to HTML):**
After writing the HTML file, present a concise text summary to the user in the conversation:
1. Quick overview (destination, dates, budget, weather)
2. Top 3 must-try foods
3. Best transport pass to get
4. One "don't miss" tip
5. File path

### Phase 7: Save and Present

Write the completed HTML to:
```
docs/plan/x-travel-guide/<destination-slug>-<date>.html
```

Example: `docs/plan/x-travel-guide/tokyo-20260715.html`

Tell the user the file path and that they can open it in any browser. If the user wants to share it, mention it's a single self-contained file (except Leaflet CDN for the map).

## Important Rules

1. **Always search for real data.** Don't make up attraction names, weather data, local tips, restaurant names, or transport fares. Use WebSearch to find current information.

2. **Geographic grouping matters.** Don't send the user across the city and back in one day. Group attractions by neighborhood. Plan food stops near midday attractions.

3. **Be specific about times.** "9:00 AM - Visit Senso-ji Temple (1.5 hours)" is better than "Morning - visit temple." Include transport duration between each stop.

4. **Include practical details.** Opening hours, ticket prices, how to get there, what to watch out for. For restaurants: signature dishes, rough cost per person, whether reservations are needed.

5. **Seasonal accuracy.** If the user says "Switzerland in December," recommend winter activities (skiing, Christmas markets), not summer hiking. Seasonal foods matter too — recommend dishes in season.

6. **Budget consistency.** All recommendations (hotels, restaurants, activities, transport mode) should match the stated budget tier. A budget trip should favor metro+bus and street food; luxury should include taxis and fine dining.

7. **Food diversity.** Across a multi-day trip, vary cuisines and dining styles. Don't recommend the same type of restaurant every day. Include at least one food street / night market evening.

8. **Transportation is part of the experience.** Recommend scenic routes when available (ferry instead of tunnel, riverside walking path instead of metro). Note first/last train times. Suggest when a taxi is worth the splurge.

9. **Self-contained HTML.** The output HTML file should work when opened directly in a browser. Only Leaflet CSS/JS loads from CDN (needed for the map).

10. **Open the file when done.** Use `open <filepath>` on macOS so the user sees the result immediately.

11. **Always include inter-city transportation comparison.** After detecting the user's location (Phase 1.5), research and present how to get from their city to the destination. Compare at minimum: 高铁, 普速火车, 飞机, 自驾. Include prices, durations, and a clear recommendation. This is one of the most practical parts of trip planning — don't skip it.

12. **精简突出亮点 (Conciseness & Highlights Principle):** Every section must be scannable — not an exhaustive encyclopedia. Users skim, they don't read every word. Apply these hard limits:

| Section | Max Items | Notes |
|---------|-----------|-------|
| Food highlight cards | **≤ 6** | Only the iconic, season-right, can't-get-elsewhere dishes |
| Food table rows | **≤ 8** | Merge similar items. Drop generic ones (e.g., skip "面窝" if already have "热干面") |
| Transport cards | **≤ 4** | Airport↔city, metro pass, ferry/unique mode, taxi/apps |
| Transport table rows | **≤ 6** | Round up costs. One line per mode, not per ride |
| Packing items per category | **≤ 8** | Highlight 2-3 critical items with `.highlight-item`, rest normal |
| Packing categories | **≤ 3** | Universal + Season + Destination-specific. Don't add sub-categories |
| Tips cards | **≤ 4** | Group: weather+events, food+culture, app/booking, transit pitfalls |
| Highlights cards | **5-6** | Top experiences, best photo, best value, hidden gems — what makes this trip special |
| Risk cards | **5-6** | With severity badges: heat, sold-out tix, traffic, rain, food safety, scams |
| Timeline stops per day | **≤ 8** | Merge adjacent short stops. Lunch + nearby sight = one timeline item |
| Getting There modes | **4** | 高铁, 普速, 飞机, 自驾 — one card each, one recommendation |
| Budget line items | **≤ 6** | Accommodation, food, attractions, transport, shopping, total |

**How to trim:** If you have 8 food cards, cut the 2 least iconic ones. If a day has 12 timeline items, merge 相邻的餐饮+景点 into one. If packing list has 15 items, keep the top 8 — travelers can figure out the rest. The guide should feel like a curated recommendation from a friend, not a Wikipedia dump.

## Example Usage

**User:** "帮我规划一下7月底去厦门玩5天，2个人，预算每人3000，喜欢美食和海边"

**What happens:**
1. Skill triggers (destination + days + budget + 旅游 keywords)
2. **Load preferences:** Check `self.md` → 无偏好配置
3. **Auto-detect location:** curl ipinfo.io → "Xi'an"
4. Parallel search: Xiamen July weather, Xiamen attractions, Xiamen food, Xi'an→Xiamen transport
5. Generate 5-day itinerary: Gulangyu day trip, Nanputuo Temple + Xiamen University, Huandao Road cycling, Zhongshan Road food crawl, Tulou day trip
6. **Getting There section:** Xi'an→Xiamen 高铁 ¥800 vs 飞机 ¥600 vs 自驾 comparison
7. Packing: July = hot/humid → UV protection, quick-dry clothes, insect repellent
8. Map: 10+ locations across all days
9. Output: `docs/plan/x-travel-guide/xiamen-202607.html`

**User:** "Plan a 3-day luxury trip to Kyoto in November for my parents (60s)"

**What happens:**
1. Skill triggers (English, destination + days + budget tier)
2. **Load preferences:** Check `self.md` → 无偏好配置
3. **Auto-detect location:** curl ipinfo.io → departure city
4. Parallel search: Kyoto November weather, Kyoto autumn attractions, Kyoto fine dining, flights from departure city
5. Generate 3-day relaxed luxury itinerary: autumn foliage temples, kaiseki dinners, private tea ceremony, rickshaw tour
6. **Getting There section:** flight options from user's city to KIX with price comparison
7. Packing: November = cool autumn → layers, comfortable walking shoes (elderly-friendly pace)
8. Output: `docs/plan/x-travel-guide/kyoto-202611.html`

**With Preferences (self.md exists):**

假设 `self.md` 内容为：
```
我不能坐飞机，出门只选高铁或火车。不吃辣，喜欢清淡的食物。
不爱徒步爬山，更倾向于城市观光和文化体验。有高原反应。
```

**User:** "帮我规划一下7月底去云南玩5天，2个人，预算每人5000"

**What happens:**
1. Skill triggers (destination + days + budget + 旅游 keywords)
2. **Load preferences:** Check `self.md` → 识别到以下偏好：
   - 不能坐飞机 → 跳过飞机方案
   - 不吃辣 → 推荐清淡饮食
   - 不爱徒步爬山 → 避免登山路线
   - 有高原反应 → 注意海拔预警
3. **Auto-detect location:** curl ipinfo.io → "Xi'an"
4. Parallel search: Yunnan July weather, Yunnan attractions (筛选平地文化景点), Yunnan food (清淡为主), Xi'an→Yunnan 高铁/火车/自驾
5. **Destination adjustment:** 云南多地海拔超过2000m，给出高原反应预警，推荐低海拔区域如昆明、大理古城（平地），避开香格里拉等高海拔地区
6. Generate 5-day itinerary: 昆明城市观光 + 滇池，大理古城漫步，丽江古城（平地区域），束河古镇，云南民族村文化体验
7. **Getting There section:** Xi'an→昆明 高铁 ¥1200 vs 普速火车 ¥400 vs 自驾 comparison（跳过飞机）
8. **Food:** 所有餐厅推荐清淡口味，避开辣味菜品
9. **Packing:** July = rainy season → waterproof gear, 高原反应药物，防晒
10. Map: 10+ locations across all days
11. Output: `docs/plan/x-travel-guide/yunnan-202607.html`，HTML 中显示偏好摘要："不能坐飞机 | 不吃辣 | 不爱徒步 | 有高原反应"
