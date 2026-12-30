"""What the player reads about every option in Setup, in the order it is shown."""

GROUPS = (
    ('Loot and items', ('diablo-loot', 'monster-drops', 'more-equipment', 'bows')),
    ('Hero and magic', ('classes', 'more-spells', 'rebalanced')),
    ('World', ('more-monsters', 'side-quests', 'time-weather', 'darkness')),
    ('Look, sound and controls', ('graphics-overhaul', 'enhanced-audio', 'wasd')),
)

# name, one line for the list, full text beside the picture
TEXTS = {
    'diablo-loot': (
        'Diablo Loot', 'Random magic gear with rarity colors',
        'Enemies and shops can have Enchanted (blue), Rare (yellow) and Legendary (orange) gear with random bonuses. '
        'Cursed gear shows what it is once you put it on.'),
    'monster-drops': (
        'Monster Drops', 'Enemies drop things that suit them, and bosses drop treasures',
        'Fighters drop weapons and armor, magic users drop scrolls and wands, animals drop nothing made by hand. '
        'Bosses always leave a named treasure, and a few more named treasures lie hidden on deep floors.'),
    'more-equipment': (
        'More Equipment', '28 new weapons, armors and other gear in each part',
        'Adds 16 weapons and 12 other pieces to each part, from sickles and bucklers to great axes, lamellar armor '
        'and potion belts. You find them in shops and in the dungeons.'),
    'bows': (
        'Bows', 'Bows and arrows you shoot from your pack',
        'Three bows and bundles of arrows are sold in weapon shops, lie in the dungeons and are carried by archers. '
        'Keep them in your pack and press T to shoot. A bow holds its own arrows, and a bundle refills it. Dexterity helps you hit.'),
    'classes': (
        'Classes and Skills', 'Five classes and 25 skills that anyone can learn',
        'Start as a Warrior, Rogue, Ranger, Mage or Priest with fitting attributes and gear, or as an Adventurer and set your own. '
        'Every new level gives you one skill point and two attribute points. All skills are open to every class. '
        'Press A for Skills (K with WASD Controls). Needs Bows.'),
    'more-spells': (
        'More Spells', 'Seven new spells for both parts',
        'Thunderclap, Drain Life, Haste, Restoration, Teleport Away, Slumber and Magic Map. '
        'You learn them from books or when you gain a level, and each has its own icon.'),
    'rebalanced': (
        'Rebalanced', 'Weak spells and attributes are worth it again',
        'Spells that cost too much mana for what they do are cheaper. Every step of Constitution and Intelligence counts '
        'toward health and mana, gaining a level restores drained attributes, and the shops '
        'in Part Two keep up with your level. Enemies are not harder.'),
    'more-monsters': (
        'More Monsters', '25 new enemies in Part One and 40 in Part Two',
        'New enemies with their own pictures join the ones you know, at depths that suit their strength.'),
    'side-quests': (
        'Side Quests', '19 side quests from new people in both parts',
        'New people arrive in the towns as you get deeper into the dungeons. They ask for lost items, hunts and other help, '
        'and pay with gold, gear or skill points. Press Q for the Quest Log (J with WASD Controls). Needs Classes and Skills.'),
    'time-weather': (
        'Time & Weather', 'Day, night, light rain and snow outside',
        'Outside, the light changes from morning to night, windows glow after dark and chimneys smoke. '
        'Light rain or snow passes now and then. Inside and below ground nothing changes.'),
    'darkness': (
        'Darkness', 'Dungeons are dark and you need a torch',
        'You only see a few steps in the dungeons unless you carry a lit torch. Torches burn out, stack in your pack and are sold in shops. '
        'Boss rooms and other important places have their own light. You can switch it off in the game. Off unless you choose it.'),
    'graphics-overhaul': (
        'Graphics Overhaul', 'New walls, textures, monster art and icons',
        'Brick walls in the castles and keeps, dark rock in the caves, mountains, better grass, water and town buildings, '
        'new doors, furniture and traps, and cleaner monster, item and toolbar icons. '
        'Places you have not seen yet are black instead of white.'),
    'enhanced-audio': (
        'Enhanced Audio', 'Music, sound effects and ambience',
        'Adds a full score with its own music for towns, story scenes and bosses, plus sounds for combat, magic, items and nature. '
        'Music, effects and ambience each have their own volume.'),
    'wasd': (
        'WASD Controls', 'Walk with W, A, S and D',
        'W, A, S and D walk. The commands that used those keys move to H, J, K and L, and the menus show the new keys. '
        'The arrow keys and the number pad work as before.'),
}
OFF = {'darkness'}                                      # everything else starts checked
# leaving these out later would leave a hero with things the game no longer knows
KEEP = ('more-monsters', 'more-equipment', 'more-spells', 'bows', 'classes', 'side-quests', 'monster-drops')
THEME_TEXTS = {
    'classic': ('Classic', 'The gray windows of the original.'),
    'warm': ('Warm Stone', 'Warm brown stone windows and buttons.'),
    'dark': ('Dark Slate', 'Dark windows with light text.'),
}
