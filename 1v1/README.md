# 🎮 Discord PvE Auto Battle – README (V1)

---

# 🔥 Changelog (Latest Updates)

## 🆕 New Systems Added

* ✅ Skill Stone system (drop song song với item)
* ✅ Skill rarity (Rare / Epic / Legend – **không ảnh hưởng sức mạnh**)
* ✅ Duplicate skill → convert thành gold
* ✅ Remove item inventory (Replace/Keep system)

## ⚙️ Updated Rules

* ❗ Thua trận chỉ nhận **10% EXP + Gold**
* ❗ Thua trận **không nhận item và skill stone**
* ❗ Accessory drop rate thấp hơn 3 lần so với armor/weapon

---

# 🎯 CORE GAME LOOP

```
Battle
→ EXP + Gold
→ Item (maybe)
→ Skill Stone (maybe)

→ Optimize build
→ Repeat
```

---

# ⚔️ COMBAT SYSTEM

## Action Gauge

* Gauge += SPD mỗi tick
* ≥ 1000 → hành động

## Damage Formula

```
effective_def = DEF × (1 - armor_pen%)
damage = ATK × multiplier - effective_def
min = 1
```

## Crit

* Base: 5% / 150%

## Lifesteal

* heal = damage × %

---

# 🔥 STATUS EFFECTS

## Burn

* 70% ATK
* có DEF
* affected bởi armor pen
* 3 turn

## Bleed

* 40% ATK
* ignore DEF
* 2 turn

## Poison

* 5% max HP
* cap = 200% ATK caster
* ignore DEF
* 3 turn

## Rules

* stack được
* snapshot khi apply

---

# 📊 BUFF / DEBUFF

* ATK ±20%
* DEF ±20%
* Crit Rate +30%
* Crit Damage +30%

Rule:

* không stack
* duration cao hơn → replace

---

# 🧠 SKILL SYSTEM

## Type

* Standard
* Event (future)

## Rarity

* Rare
* Epic
* Legend

👉 **Rarity không ảnh hưởng sức mạnh**

---

# 💎 SKILL STONE

## Drop

* 5% mỗi trận
* độc lập với item

## Rarity

* Rare 70%
* Epic 25%
* Legend 5%

## Use

* mở random skill cùng rarity

## Duplicate

| Rarity | Gold |
| ------ | ---- |
| Rare   | 50   |
| Epic   | 120  |
| Legend | 300  |

---

# 🧩 SKILL POOL

## 🟢 Rare

* Power Strike
* Burning Slash
* Attack Stance
* Armor Break

## 🔵 Epic

* Bleeding Strike
* Toxic Strike
* Critical Focus

## 🟣 Legend

* Life Drain
* Berserk Slash
* Guardian Stance

---

# 🧌 MONSTER SYSTEM

## Archetype

### Orc

* HP ×2.2
* ATK ×1.3
* SPD ×0.7

### Goblin

* HP ×0.6
* ATK ×1.6
* SPD ×1.5

### Skeleton

* DEF ×1.3

### Shadow

* Crit Rate 50%
* Crit Damage 200%

---

# 🏰 DUNGEON SYSTEM

| Dungeon | Difficulty |
| ------- | ---------- |
| D1      | 0.85       |
| D2      | 1.0        |
| D3      | 1.5        |
| D4      | 3.0        |
| D5      | 5.0        |

---

# 🎁 ITEM SYSTEM

## ❗ No Inventory System

* Replace → mất item cũ
* Keep → mất item mới

---

## Slot Drop Weight

* Weapon: 3
* Armor: 3
* Gloves: 3
* Pants: 3
* Ring: 1
* Necklace: 1

---

## Tier Restriction

| Dungeon | Tier  |
| ------- | ----- |
| D1      | T1    |
| D2      | T1–T2 |
| D3      | T1–T2 |
| D4      | T1–T3 |
| D5      | T1–T3 |

---

# 📊 MAIN STATS

### Weapon

* 20 / 50 / 150 ATK

### Armor

* 100 / 250 / 1000 HP

### Gloves

* 10 / 25 / 125 DEF

### Pants

* SPD: 10 / 20 / 40
* HP: 100 / 250 / 1000

### Necklace

* %ATK / Crit Rate / Crit Damage

### Ring

* %ATK / %HP

---

# 🔧 SUBSTATS

## Pool

* %ATK
* %HP
* %DEF
* DEF
* SPD
* Crit Rate
* Crit Damage

## Range

* %ATK: 1–5%
* %HP: 3–7%
* %DEF: 6–10%
* DEF: 5–25
* SPD: 5–15
* Crit Rate: 5–10%
* Crit Damage: 10–15%

## Rules

* không trùng main stat
* không trùng nhau

---

# 🧑 PLAYER DATA

* user_id
* level
* exp
* gold
* equipment (6 slots)
* owned_skills
* equipped_skills
* dungeon progress

---

# 📈 EXP SYSTEM

```
EXP = 100 + (level - 1) × 50
```

---

# ⚔️ BATTLE FLOW

## Victory

* 100% EXP
* 100% Gold
* roll item
* roll skill stone

## Defeat

* 10% EXP
* 10% Gold
* ❌ no item
* ❌ no skill stone

---

# 🎮 BUILD TYPES

## Burst

* Power Strike
* Armor Break
* Attack Stance

## DoT

* Burning Slash
* Bleeding Strike
* Toxic Strike

## Sustain

* Life Drain
* Guardian Stance

---

# 🚀 STATUS

✔ Core system complete
✔ Ready for implementation

---
