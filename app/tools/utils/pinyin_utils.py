from pypinyin.core import lazy_pinyin


def normalize_city(city: str) -> str:
    # 如果包含中文，则转换成拼音
    if any("\u4e00" <= char <= "\u9fff" for char in city):
        return "".join(lazy_pinyin(city))

    return city