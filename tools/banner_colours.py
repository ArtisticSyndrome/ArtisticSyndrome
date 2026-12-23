"""Card colours per banner scene, in play order: (text tint, flat card colour)."""
SAMURAI_CARDS = {  # keep the key in step with SAMURAI in banner.py
    "kurosawa": {"dark": ("#d9545a", "#222222"), "light": ("#b0222c", "#ededed")},
    "forest":   {"dark": ("#93b89a", "#142019"), "light": ("#2f6b45", "#eef4ee")},
    "ginkgo":   {"dark": ("#d6a24e", "#221a0d"), "light": ("#8a5b0c", "#faf3e3")},
}
SAMURAI = "kurosawa"
SCENES = {
    theme: [cyber, SAMURAI_CARDS[SAMURAI][theme], lofi]
    for theme, cyber, lofi in (
        ("dark",  ("#e784bb", "#171c42"), ("#dd9a72", "#2b1a14")),
        ("light", ("#a8336f", "#eef0fb"), ("#9a4f28", "#fbf0ea")),
    )
}
