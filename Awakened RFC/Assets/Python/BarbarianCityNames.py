from CvPythonExtensions import CyGlobalContext, plotDistance

# Approximate homelands on the XL map, using in-game (x, y) coordinates.
# Use proper names so the stored city name is identical on every client.
HOMELANDS = (
    (10, 98, (u'Inupiat', u'Yupik')),
    (32, 99, (u'Inuit', u'Inuvialuit')),
    (55, 96, (u'Kalaallit', u'Tunumiit')),
    (14, 86, (u'Haida', u'Tlingit', u'Tsimshian')),
    (19, 80, (u'Chinook', u'Chehalis', u'Kalapuya')),
    (17, 72, (u'Miwok', u'Ohlone', u'Chumash')),
    (25, 68, (u'Din\u00e9', u'Apache', u'Zuni')),
    (30, 82, (u'Lakota', u'Mandan', u'Hidatsa')),
    (40, 84, (u'Ojibwe', u'Odawa', u'Potawatomi')),
    (37, 75, (u'Cahokia', u'Illinois', u'Osage')),
    (46, 83, (u'Onondaga', u'Seneca', u'Mohawk')),
    (53, 87, (u'Mi\u2019kmaq', u'Wolastoqiyik')),
    (43, 71, (u'Cherokee', u'Muscogee', u'Choctaw')),
    (28, 60, (u'Nahuas', u'Pur\u00e9pecha', u'Zapoteci')),
    (34, 54, (u'K\u02bciche\u02bc', u'Kaqchikel', u'Ch\u02bcol')),
    (47, 57, (u'Ta\u00edno', u'Kalinago')),
    (38, 47, (u'Muisca', u'Tairona', u'Guane')),
    (46, 48, (u'Lokono', u'Warao', u'Kari\u02bcna')),
    (45, 37, (u'Chim\u00fa', u'Moche', u'Chachapoya')),
    (49, 28, (u'Aymara', u'Colla', u'Lupaqa')),
    (56, 38, (u'Munduruku', u'Tikuna', u'Kayap\u00f3')),
    (64, 29, (u'Tupinamb\u00e1', u'Potiguara', u'Tupiniquim')),
    (57, 20, (u'Guaran\u00ed', u'Charr\u00faa')),
    (49, 13, (u'Mapuche', u'Tehuelche')),
    (83, 95, (u'Picts', u'Caledonii', u'Verturiones')),
    (80, 90, (u'Gaels', u'Ulaid', u'Connachta')),
    (86, 87, (u'Angles', u'Saxons', u'Jutes')),
    (89, 80, (u'Parisii', u'Arverni', u'Aedui')),
    (82, 71, (u'Vettones', u'Vaccaei', u'Celtiberi')),
    (80, 69, (u'Lusitani', u'Gallaeci')),
    (96, 73, (u'Etrusci', u'Latini', u'Samnites')),
    (98, 83, (u'Alemanni', u'Baiuvarii', u'Thuringii')),
    (100, 94, (u'Dani', u'Geats', u'Svear')),
    (104, 100, (u'S\u00e1mi',)),
    (109, 91, (u'Curonians', u'Prussians', u'Lithuanians')),
    (108, 81, (u'Avars', u'Gepids', u'Dacians')),
    (111, 73, (u'Getae', u'Thracians', u'Triballi')),
    (120, 83, (u'Scythians', u'Sarmatians', u'Cimmerians')),
    (129, 78, (u'Alans', u'Circassians', u'Khazars')),
    (115, 69, (u'Hittites', u'Phrygians', u'Lydians')),
    (119, 62, (u'Aramaeans', u'Canaanites', u'Nabataeans')),
    (126, 67, (u'Hurrians', u'Assyrians', u'Kassites')),
    (132, 62, (u'Elamites', u'Medes', u'Parthians')),
    (126, 53, (u'Kindah', u'Sabaeans', u'Himyarites')),
    (86, 61, (u'Mauri', u'Gaetuli')),
    (94, 63, (u'Numidians', u'Massyles', u'Masaesyli')),
    (101, 61, (u'Garamantes', u'Nasamones', u'Libu')),
    (110, 53, (u'Medjay', u'Kushites', u'Beja')),
    (82, 48, (u'Mandinka', u'Soninke', u'Wolof')),
    (94, 44, (u'Nok', u'Yoruba', u'Igbo')),
    (101, 36, (u'Kongo', u'Teke', u'Yaka')),
    (116, 45, (u'Afari', u'Oromo', u'Somali')),
    (113, 34, (u'Ganda', u'Nyamwezi', u'Sukuma')),
    (111, 23, (u'Shona', u'Tswana', u'Nguni')),
    (105, 17, (u'Nama', u'Khoikhoi', u'San')),
    (121, 21, (u'Vezo', u'Sakalava', u'Merina')),
    (138, 72, (u'Sogdians', u'Bactrians', u'Saka')),
    (147, 66, (u'Puru', u'Gandhari', u'Kamboja')),
    (152, 59, (u'Munda', u'Gond', u'Santal')),
    (148, 51, (u'Tamil', u'Chera', u'Pandya')),
    (161, 67, (u'Pyu', u'Mon', u'Karen')),
    (167, 54, (u'Khmer', u'Cham', u'Kui')),
    (168, 70, (u'Baiyue', u'Dong', u'Yao')),
    (167, 78, (u'Qiang', u'Rong', u'Di')),
    (154, 71, (u'Bodpa', u'Zhangzhung')),
    (160, 86, (u'Xiongnu', u'Xianbei', u'Donghu')),
    (143, 88, (u'Kipchak', u'Cuman', u'Oghuz')),
    (151, 100, (u'Evenki', u'Ket', u'Selkup')),
    (174, 98, (u'Sakha', u'Even', u'Yukaghir')),
    (185, 90, (u'Nivkh', u'Uilta', u'Ulchi')),
    (186, 78, (u'Ainu', u'Emishi')),
    (180, 75, (u'Buyeo', u'Okjeo', u'Ye')),
    (176, 50, (u'Tagalog', u'Visayan', u'Ifugao')),
    (171, 40, (u'Melayu', u'Minangkabau', u'Aceh')),
    (180, 42, (u'Dayak', u'Ngaju', u'Iban')),
    (188, 39, (u'Dani', u'Asmat', u'Marind')),
    (175, 23, (u'Noongar', u'Yamatji', u'Martu')),
    (186, 26, (u'Arrernte', u'Yolngu', u'Warlpiri')),
    (188, 15, (u'Wiradjuri', u'Kulin', u'Palawa')),
    (197, 15, (u'M\u0101ori', u'Ng\u0101i Tahu', u'Ng\u0101ti Toa')),
    (197, 36, (u'iTaukei', u'Tongan', u'Samoan')),
    (7, 47, (u'M\u0101\u02bbohi', u'Marquesans', u'Tuamotu')),
)


def assignName(city):
    x, y = city.getX(), city.getY()
    nearest = min([(plotDistance(x, y, a, b), index) for index, (a, b, names) in enumerate(HOMELANDS)])[1]
    names = HOMELANDS[nearest][2]
    for name in names:
        city.setName(name, False)
        if city.getNameKey() == name:
            return

    # Reuse the local name with a number once every name in the pool is in use.
    count = CyGlobalContext().getPlayer(city.getOwner()).getNumCities()
    for number in range(2, count + 2):
        name = u'%s %d' % (names[0], number)
        city.setName(name, False)
        if city.getNameKey() == name:
            return
