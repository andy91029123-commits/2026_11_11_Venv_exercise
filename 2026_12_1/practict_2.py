from typing import cast, override

import streamlit as st


class Hero:
    game_world: str = "Land between"
    total_heroes: int = 0
    name: str
    hp: int
    attack_power: int
    defence: int

    def __init__(
        self,
        name: str,
        hp: int = 100,
        attack_power: int = 15,
        defence: int = 10,
    ) -> None:
        self.name = name
        self.hp = hp
        self.attack_power = attack_power
        self.defence = defence
        Hero.total_heroes += 1

    def show_status(self) -> str:
        return f"【{self.name}】HP: {self.hp}｜攻擊力: {self.attack_power}"

    def heal(self, amount: int) -> bool:
        if amount <= 0:
            return False
        self.hp += amount
        return True

    def attack(self, target: "Hero") -> int:
        damage = self.attack_power
        target.hp = max(0, target.hp - damage)
        return damage

    @override
    def __str__(self) -> str:
        return (
            f"{self.name} HP:{self.hp} 攻擊力:{self.attack_power} "
            f"防禦力:{self.defence}"
        )


class Warrior(Hero):
    armor: int

    def __init__(
        self,
        name: str,
        hp: int = 150,
        attack_power: int = 20,
        defence: int = 15,
        armor: int = 10,
    ) -> None:
        super().__init__(name, hp, attack_power, defence)
        self.armor = armor

    def shield_bash(self, target: Hero) -> int:
        damage = self.attack_power + self.armor
        target.hp = max(0, target.hp - damage)
        return damage


class Mage(Hero):
    mp: int

    def __init__(
        self,
        name: str,
        hp: int = 80,
        attack_power: int = 25,
        defence: int = 5,
        mp: int = 50,
    ) -> None:
        super().__init__(name, hp, attack_power, defence)
        self.mp = mp

    def fireball(self, target: Hero) -> int | None:
        if self.mp < 10:
            return None
        damage = self.attack_power + 15
        target.hp = max(0, target.hp - damage)
        self.mp -= 10
        return damage


st.set_page_config(
    page_title="角色冒險學院｜物件導向展示",
    page_icon=":material/swords:",
    layout="wide",
)

arthur = Warrior("亞瑟")
merlin = Mage("梅林")


def initialize_battle() -> None:
    defaults: dict[str, int | list[str]] = {
        "boss_hp": 300,
        "warrior_hp": arthur.hp,
        "mage_hp": merlin.hp,
        "mage_mp": merlin.mp,
        "battle_log": ["冒險開始！亞瑟與梅林遭遇巨龍。"],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def record_battle(message: str) -> None:
    battle_log = cast(list[str], st.session_state["battle_log"])
    battle_log.append(message)


def shield_bash() -> None:
    boss_hp = cast(int, st.session_state["boss_hp"])
    if boss_hp == 0:
        record_battle("巨龍已被擊敗，無法繼續攻擊。")
        return

    warrior = Warrior("亞瑟", hp=cast(int, st.session_state["warrior_hp"]))
    dragon = Hero("巨龍", hp=boss_hp)
    damage = warrior.shield_bash(dragon)
    st.session_state["boss_hp"] = dragon.hp
    record_battle(f"亞瑟使出盾牌衝擊，造成 {damage} 點傷害！巨龍剩餘 HP：{dragon.hp}")


def cast_fireball() -> None:
    boss_hp = cast(int, st.session_state["boss_hp"])
    mage_mp = cast(int, st.session_state["mage_mp"])
    if boss_hp == 0:
        record_battle("巨龍已被擊敗，無法繼續攻擊。")
        return
    if mage_mp < 10:
        record_battle("梅林魔力不足，無法施放火球術。")
        return

    mage = Mage("梅林", mp=mage_mp)
    dragon = Hero("巨龍", hp=boss_hp)
    damage = mage.fireball(dragon)
    if damage is None:
        record_battle("梅林魔力不足，無法施放火球術。")
        return

    st.session_state["boss_hp"] = dragon.hp
    st.session_state["mage_mp"] = mage.mp
    record_battle(
        f"梅林施放火球術，造成 {damage} 點傷害！巨龍剩餘 HP：{dragon.hp}，梅林剩餘 MP：{mage.mp}"
    )


def heal_warrior() -> None:
    warrior_hp = cast(int, st.session_state["warrior_hp"])
    warrior = Warrior("亞瑟", hp=warrior_hp)
    warrior.heal(20)
    st.session_state["warrior_hp"] = warrior.hp
    record_battle(f"亞瑟使用治療術，回復 20 點 HP，目前 HP：{warrior.hp}")


def reset_battle() -> None:
    st.session_state["boss_hp"] = 300
    st.session_state["warrior_hp"] = arthur.hp
    st.session_state["mage_hp"] = merlin.hp
    st.session_state["mage_mp"] = merlin.mp
    st.session_state["battle_log"] = ["冒險開始！亞瑟與梅林遭遇巨龍。"]


initialize_battle()

st.title("角色冒險學院", icon=":material/swords:")
st.caption("用一場奇幻冒險，認識 Python 的類別、物件、屬性、方法與繼承。")

st.badge("互動教學", icon=":material/school:", color="blue")
overview_tabs = st.tabs(["物件與方法", "類別屬性", "繼承與戰鬥"])

with overview_tabs[0]:
    st.subheader("從資料字典到角色物件")
    st.write(
        "字典可以收納角色資料；類別則像設計圖，能把資料和操作資料的方法放在一起。"
    )

    dictionary_column, object_column = st.columns(2)
    with dictionary_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**傳統寫法：字典＋函式**")
            st.code(
                """hero = {"name": "亞瑟", "hp": 120, "attack": 20}
hero["hp"] -= 20""",
                language="python",
            )
            st.caption("資料和操作分開管理。")

    with object_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**物件導向：類別＋實例**")
            st.code(
                """class Hero:
    def __init__(self, name, hp=100):
        self.name = name
        self.hp = hp

arthur = Hero("亞瑟", hp=120)""",
                language="python",
            )
            st.caption("每個實例都會保存自己的角色狀態。")

    st.subheader("角色狀態")
    hero_columns = st.columns(2)
    for column, hero in zip(hero_columns, (arthur, merlin)):
        with column:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{hero.name}**")
                st.metric("生命值 HP", hero.hp)
                st.metric("攻擊力", hero.attack_power)
                st.caption(f"實例型別：`{type(hero).__name__}`")

    with st.expander("查看角色方法範例"):
        st.write("`show_status()` 顯示角色狀態、`attack(target)` 攻擊目標，而 `heal(amount)` 回復角色生命值。")
        st.code(
            """arthur = Hero("亞瑟", hp=120, attack_power=25)
slime = Hero("史萊姆", hp=40, attack_power=5)
arthur.attack(slime)
arthur.heal(10)""",
            language="python",
        )

with overview_tabs[1]:
    st.subheader("共用設定 vs. 個人狀態")
    st.write("類別屬性由所有角色共用；實例屬性則屬於單一角色，修改亞瑟的生命值不會改變梅林的生命值。")

    shared_column, personal_column = st.columns(2)
    with shared_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/public: 類別屬性**")
            st.metric("冒險世界", Hero.game_world)
            st.metric("範例角色數", Hero.total_heroes)
            st.code(
                """class Hero:
    game_world = "Land between"
    total_heroes = 0""",
                language="python",
            )
    with personal_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/person: 實例屬性**")
            st.metric("亞瑟 HP", arthur.hp)
            st.metric("梅林 HP", merlin.hp)
            st.code(
                """self.name = name
self.hp = hp
self.attack_power = attack_power""",
                language="python",
            )

    st.info(
        "亞瑟與梅林共用同一個冒險世界，但各自有不同的 HP、攻擊力與職業專屬能力。",
        icon=":material/lightbulb:",
    )
    st.markdown("**物件的字串表示**")
    st.code(
        """print(arthur)
# 亞瑟 HP:120 攻擊力:25 防禦力:15""",
        language="python",
    )

with overview_tabs[2]:
    st.subheader("繼承：沿用共同能力，再擴充專屬技能")
    st.write("`Warrior` 和 `Mage` 都繼承 `Hero`，共享基本能力並擴充護甲或魔力等職業技能。")

    warrior_column, mage_column = st.columns(2)
    with warrior_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/shield: 戰士 Warrior**")
            st.metric("護甲值", 10)
            st.code(
                """class Warrior(Hero):
    def __init__(self, name, armor=10):
        super().__init__(name)
        self.armor = armor

    def shield_bash(self, target):
        damage = self.attack_power + self.armor""",
                language="python",
            )
    with mage_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/auto_awesome: 法師 Mage**")
            st.metric("魔力值 MP", cast(int, st.session_state["mage_mp"]))
            st.code(
                """class Mage(Hero):
    def __init__(self, name, mp=50):
        super().__init__(name)
        self.mp = mp

    def fireball(self, target):
        damage = self.attack_power + 15""",
                language="python",
            )

    st.subheader("回合制戰鬥體驗")
    st.caption("按下技能按鈕，觀察繼承自 Hero 的角色如何使用自己的專屬技能。")

    boss_hp = cast(int, st.session_state["boss_hp"])
    warrior_hp = cast(int, st.session_state["warrior_hp"])
    mage_hp = cast(int, st.session_state["mage_hp"])
    mage_mp = cast(int, st.session_state["mage_mp"])

    boss_column, warrior_status, mage_status = st.columns(3)
    with boss_column:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/pets: 巨龍**")
            st.metric("生命值 HP", boss_hp)
            st.progress(boss_hp / 300, text=f"{boss_hp} / 300 HP")
    with warrior_status:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/shield: 亞瑟**")
            st.metric("生命值 HP", warrior_hp)
            st.progress(min(warrior_hp / 150, 1.0), text=f"{warrior_hp} HP")
    with mage_status:
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/auto_awesome: 梅林**")
            st.metric("生命值 HP", mage_hp)
            st.progress(mage_hp / 80, text=f"{mage_hp} / 80 HP")
            st.metric("魔力值 MP", mage_mp)
            st.progress(mage_mp / 50, text=f"{mage_mp} / 50 MP")

    action_column, heal_column, reset_column = st.columns(3, vertical_alignment="bottom")
    with action_column:
        st.button(
            "盾牌衝擊（30 傷害）",
            icon=":material/shield:",
            width="stretch",
            on_click=shield_bash,
            key="shield_bash_button",
        )
    with heal_column:
        st.button(
            "治療亞瑟（+20 HP）",
            icon=":material/healing:",
            width="stretch",
            on_click=heal_warrior,
            key="heal_warrior_button",
        )
    with reset_column:
        st.button(
            "重新開始",
            icon=":material/restart_alt:",
            width="stretch",
            on_click=reset_battle,
            key="reset_battle_button",
        )

    st.button(
        "火球術（40 傷害，消耗 10 MP）",
        icon=":material/local_fire_department:",
        width="stretch",
        on_click=cast_fireball,
        key="fireball_button",
        disabled=mage_mp < 10 or boss_hp == 0,
    )

    st.markdown("**戰鬥紀錄**")
    for message in reversed(cast(list[str], st.session_state["battle_log"])):
        st.caption(message)

st.caption("教學內容依據 class_practict_1.ipynb 的 Hero、Warrior 與 Mage 範例整理。")
