"""방에 놓을 물건의 목록: 서로 바꿔 쓸 수 있는 소품, 집마다 다른 살림살이, 가게와 공장의 차림.

tools/interior/build.py가 읽는다. 칸 하나는 KIND의 이름이거나 소품 이름이다. KIND이면 그 가운데 하나를 고르는데,
한 건물 안에서는 방마다 차례로 다른 것을 고르고 한 방 안에서는 되도록 같은 것을 두 번 놓지 않는다.
물건의 종류는 사진, 단면도, 글에서 온 것과 같은 때 홍콩의 흔한 살림을 섞었다(data/props_*.csv의 근거).
어느 집에 누가 살았는지, 어느 방이 무엇이었는지는 지어낸 것이다.
"""

KIND = {
    # 집
    "침대 하나": ["bed_iron", "bed_board", "bed_net", "bed_divan", "bed_canvas", "bed_floor"],
    "침대 여럿": ["bed_bunk", "bed_loft", "bed_triple", "bed_platform"],
    "옷장": ["wardrobe", "wardrobe_arch", "wardrobe_mirror", "wardrobe_slide", "wardrobe_vinyl", "closet_steel", "rail_curtain"],
    "옛 옷장": ["chests_camphor", "wardrobe_arch", "chest_tall", "wardrobe"],
    "서랍": ["chest_tall", "dresser", "drawers_plastic", "chests_camphor"],
    "텔레비전": ["tv_drawers", "tv_legs", "tv_console", "tv_trolley", "tv_bracket"],
    "부엌": ["kitchen_counter", "kitchen_slab", "kitchen_unit", "kitchen_stand", "kitchen_table"],
    "옛 부엌": ["kitchen_clay", "kitchen_slab", "kitchen_table", "kitchen_stand"],
    "부엌벽": ["dish_rack", "cabinet_wall", "utensil_rail", "shelf_kitchen"],
    "찬장": ["cupboard_mesh", "fridge_home", "fridge_double", "fridge_small", "cabinet_glass"],
    "작은 냉장고": ["fridge_small", "fridge_home"],
    "씻기": ["sink_stand", "basin_mirror", "wash_tub", "washer_tub", "washer_top", "laundry_basket"],
    "밥상": ["table_meal", "table_round", "table_oilcloth", "table_flap", "table_low", "table_dinette"],
    "앉기": ["sofa_print", "sofa_slat", "sofa_vinyl", "armchair_wood", "bench_long", "chair_rattan"],
    "의자": ["chair_folding", "stools_stack", "chair_rattan", "deckchair", "chair_rocking", "armchair_wood"],
    "신단": ["altar_home", "altar_floor", "altar_kwan", "altar_ancestor", "altar_paper"],
    "그림": ["clock_calendar", "pictures_wall", "picture_landscape", "calendar_girl", "calendar_day", "clock_pendulum", "clock_round", "photos_frame", "scroll_pair"],
    "벽걸이": ["hooks_bags", "mirror_wall", "pinboard", "shelf_corner", "posters_film", "shelf_radio", "plant_vine", "clothes_line"],
    "선반": ["shelf_angle", "crates_shelf", "bookcase", "cabinet_glass", "shelf_luggage", "luggage_stack"],
    "빨래": ["clothes_rail", "clothes_line", "ironing", "laundry_basket", "rail_curtain"],
    "바람": ["fan_stand", "fan_desk", "fan_box", "fan_stand", "fan_desk", "fan_wall"],
    "신": ["shoe_rack", "shoe_cabinet", "shoes_heap", "slippers"],
    "화분": ["plant_pot", "plant_rubber", "plant_kumquat", "plant_vine", "aquarium"],
    "짐": ["carton_stack", "bags_tartan", "papers_bundle", "luggage_stack", "crates_bottles_jar", "cartons_folded", "sack_stack"],
    "물": ["water_cans", "water_urn", "jerrycans", "gas_cylinder", "heater_gas"],
    "잔살림": ["bin_pedal", "cat_box", "phone_stand", "rice_dispenser", "sacks_rice", "tins_dried", "hotpot_floor", "bin_broom", "stools_stack"],
    "소리": ["hifi_stand", "shelf_radio", "phone_stand"],
    "아이": ["crib", "baby_walker", "tricycle", "toys_floor"],
    "부업": ["work_flowers", "work_garment", "work_boxes", "sewing_electric", "sewing_treadle"],
    "공부": ["desk_study", "bookcase", "table_flap"],
    # 어느 가게와 공장에나
    "공장짐": ["carton_stack", "trolley_hand", "trolley_flat", "sack_stack", "sacks_plastic", "cartons_folded"],
    "공장벽": ["clock_time", "sign_smoke", "switchboard", "shelf_ply", "clock_round", "calendar_girl", "pinboard"],
    "공장통": ["drums_oil", "tub_blue", "barrel_red", "jerrycans", "crates_basins", "water_cans"],
    "공장선반": ["rack_angle", "shelf_moulds", "tray_rack", "shelf_angle"],
    "공장바람": ["fan_drum", "fan_stand", "fan_box"],
    "물일": ["sink_work", "sink_triple", "crates_basins", "tub_blue"],
    "쉬는 자리": ["table_flap", "stools_stack", "bench_long", "water_urn", "chair_folding", "condiment_table"],
    "저울": ["scale_platform", "trolley_flat"],
    "자루": ["sack_stack", "sacks_plastic", "sacks_rice", "trolley_flat"],
    "냉장고": ["cold_store", "freezer_work"],
    "기다리는 의자": ["bench_long", "chair_folding", "bench_waiting", "stools_stack"],
    "가게벽": ["clock_calendar", "clock_round", "calendar_girl", "mirror_wall", "pinboard", "pictures_wall"],
}

# 집의 살림살이: (얼마나 흔한가, 먼저 놓을 것, 나머지)
LIFE = {
    "오래 산 노부부": (5, ["침대 하나", "옛 부엌", "신단", "옛 옷장"],
                  ["밥상", "그림", "의자", "서랍", "그림", "물", "바람", "shelf_radio", "화분", "잔살림", "tins_dried", "부엌벽", "신", "짐", "table_blackwood", "sewing_treadle", "선반", "벽걸이"]),
    "아이 있는 젊은 집": (5, ["침대 여럿", "부엌", "텔레비전", "옷장"],
                   ["아이", "밥상", "찬장", "씻기", "아이", "빨래", "벽걸이", "앉기", "바람", "신", "그림", "신단", "부엌벽", "공부", "짐", "잔살림", "서랍", "아이"]),
    "여럿이 자는 합숙방": (3, ["bed_triple", "침대 여럿", "bed_cage", "부엌"],
                   ["벽걸이", "빨래", "bags_tartan", "잔살림", "fan_wall", "신", "stools_stack", "짐", "shelf_luggage", "텔레비전", "물", "침대 하나", "luggage_stack", "씻기", "posters_film", "밥상", "부엌벽"]),
    "부업하는 집": (4, ["부업", "침대 여럿", "부엌", "옷장"],
               ["짐", "밥상", "신단", "부업", "바람", "텔레비전", "그림", "carton_stack", "빨래", "찬장", "잔살림", "신", "물", "벽걸이", "의자", "선반", "부엌벽"]),
    "학생이 있는 집": (3, ["침대 여럿", "공부", "부엌", "옷장"],
                ["bookcase", "텔레비전", "밥상", "posters_film", "찬장", "바람", "신", "앉기", "신단", "hooks_bags", "소리", "그림", "서랍", "빨래", "짐", "화분", "씻기", "부엌벽"]),
    "살림이 적은 집": (3, ["침대 하나", "옛 부엌", "밥상"],
                ["짐", "물", "벽걸이", "crates_shelf", "신", "그림", "빨래", "의자", "altar_paper", "fan_desk", "잔살림", "씻기", "짐", "부엌벽", "서랍"]),
    "혼자 사는 사람": (3, ["침대 하나", "텔레비전", "kitchen_stand"],
                ["소리", "deckchair", "posters_film", "옷장", "잔살림", "의자", "바람", "벽걸이", "선반", "짐", "신", "aquarium", "작은 냉장고", "씻기", "물", "밥상", "그림"]),
    "살림이 넉넉한 집": (3, ["앉기", "tv_console", "kitchen_unit", "침대 하나"],
                 ["wardrobe_slide", "fridge_double", "table_dinette", "hifi_stand", "화분", "washer_top", "신단", "그림", "aquarium", "shoe_cabinet", "dresser", "바람", "부엌벽", "빨래", "phone_stand", "벽걸이", "공부"]),
}

# 가게와 공장: (먼저 놓을 것, 나머지). 첫 칸의 물건이 하나도 들어가지 않는 방은 집으로 바꾼다
SHOPS = {
    "사탕": (["사탕상", "kettle_candy", "tray_rack"], ["wrapper_candy", "자루", "공장벽", "공장짐", "물일", "공장바람", "저울", "공장통", "jars_sweets", "shelf_kitchen", "쉬는 자리", "벽걸이"]),
    "만두": (["만두상", "pots_burner", "steam_cabinet"], ["mill_wet", "냉장고", "tray_rack", "자루", "roller_dough", "물일", "부엌벽", "신단", "gas_cylinder", "공장통", "공장벽", "공장바람", "쉬는 자리"]),
    "어묵": (["어묵상", "vat_fishball", "냉장고"], ["물일", "mincer_meat", "crates_basins", "공장통", "저울", "공장벽", "공장바람", "tray_rack", "pots_burner", "부엌벽", "신단", "쉬는 자리", "공장짐"]),
    "국수": (["국수기계", "bench_noodle", "noodle_rack"], ["trays_noodle", "국수기계", "자루", "공장벽", "pots_burner", "물일", "저울", "신단", "공장통", "공장바람", "공장짐", "쉬는 자리", "noodle_rack"]),
    "플라스틱": (["사출기", "사출기", "공장선반"], ["공장벽", "공장짐", "grinder_plastic", "sacks_plastic", "공장바람", "공장통", "compressor", "공장짐", "쉬는 자리", "그림", "신단"]),
    "고무": (["press_rubber", "plungers_pile", "공장선반"], ["compressor", "공장짐", "공장벽", "drums_oil", "공장바람", "rack_angle", "bin_broom", "쉬는 자리", "sacks_plastic", "신단", "그림", "공장통"]),
    "장난감": (["bench_toys", "bench_paint", "사출기"], ["rack_dolls", "공장짐", "grinder_plastic", "공장선반", "공장벽", "sacks_plastic", "공장바람", "쉬는 자리", "carton_stack", "그림", "clothes_rail"]),
    "판금": (["쇠기계", "bench_metal", "쇠기계"], ["rack_sheet", "welding_set", "tools_wall", "공장벽", "compressor", "공장통", "공장선반", "쇠기계", "공장바람", "쉬는 자리", "신단", "그림"]),
    "방적": (["실기계", "yarn_shelf", "실기계"], ["winder_cone", "공장벽", "공장짐", "sacks_plastic", "공장바람", "bolts_factory", "쉬는 자리", "그림", "저울", "신단", "carton_stack"]),
    "봉제": (["sewing_row", "cutting_table", "bolts_factory"], ["press_steam", "sewing_row", "cloth_bolts", "공장짐", "공장벽", "knitter_flat", "clothes_rail", "공장바람", "쉬는 자리", "신단", "그림", "work_garment"]),
    "목공": (["나무일", "나무일", "공장선반"], ["tools_wall", "공장짐", "공장벽", "공장바람", "drums_oil", "bin_broom", "쉬는 자리", "신단", "그림", "luggage_stack", "공장통"]),
    "화장지": (["종이기계", "paper_stack", "종이기계"], ["공장벽", "공장짐", "trolley_hand", "공장바람", "저울", "carton_stack", "쉬는 자리", "papers_bundle", "그림", "신단"]),
    "돼지구이": (["roast_oven", "vat_scald", "pig_rail"], ["block_chop", "물일", "gas_cylinder", "공장통", "냉장고", "altar_floor", "공장벽", "공장바람", "저울", "부엌벽", "쉬는 자리"]),
    "소시지": (["소시지걸이", "mincer_meat", "sausage_stuffer"], ["소시지걸이", "block_chop", "냉장고", "물일", "공장통", "공장벽", "저울", "공장바람", "쉬는 자리", "신단", "공장짐"]),
    "빵": (["화덕", "sheeter_pastry", "proofer"], ["dough_mixer", "tray_rack", "자루", "steamer_stack", "roller_dough", "shelf_ply", "공장벽", "물일", "신단", "공장바람", "냉장고", "쉬는 자리", "저울"]),
    "치과": (["치과의자", "치과기구", "이 작업대"], ["medicine_cabinet", "치과벽", "basin_mirror", "steriliser", "기다리는 의자", "치과벽", "가게벽", "medicine_drawers", "바람", "신단", "phone_stand", "화분", "shelf_office"]),
    "진료소": (["doctor_desk", "exam_couch", "trolley_medicine"], ["medicine_cabinet", "진료벽", "screen_folding", "scale_person", "steriliser", "basin_mirror", "기다리는 의자", "closet_steel", "바람", "진료벽", "cabinet_file", "가게벽", "medicine_drawers"]),
    "한약방": (["약장", "약방판매대", "약장"], ["jars_wine", "table_pulse", "medicine_drawers", "chair_rattan", "scroll_pair", "신단", "bird_stand", "chart_eyes", "tins_dried", "clock_pendulum", "sacks_rice", "sack_stack", "바람", "table_blackwood"]),
    "식당": (["식탁", "식당부엌", "식당부엌"], ["식탁", "음료", "menu_strips", "roast_window", "sink_triple", "cafe_bar", "식탁", "신단", "바람", "가게벽", "부엌벽", "stools_stack", "crates_bottles_jar", "sacks_rice"]),
    "마작": (["마작상"], ["trolley_tea", "신단", "가게벽", "바람", "텔레비전", "음료", "hooks_bags", "기다리는 의자", "shelf_corner", "water_urn", "hooks_bags", "cabinet_wall"]),
    "이발소": (["이발의자", "이발거울", "이발의자"], ["trolley_barber", "sink_shampoo", "sign_rates", "hair_dryer", "basin_mirror", "기다리는 의자", "rack_magazines", "가게벽", "바람", "텔레비전", "신단", "clothes_rail", "calendar_girl", "이발거울"]),
    "학교": (["책상", "blackboard", "책상"], ["teacher_desk", "책상", "map_world", "bookcase_school", "organ_reed", "fan_wall", "clock_round", "hooks_bags", "책상", "photos_frame", "cabinet_file", "water_urn", "bench_long"]),
    "부동산": (["사무책상", "cabinet_file"], ["board_flats", "safe_iron", "shelf_office", "앉기", "table_tea", "altar_floor", "chair_folding", "바람", "가게벽", "화분", "closet_steel", "picture_landscape", "phone_stand"]),
    "가게": (["가게선반", "판매대", "가게선반"], ["음료", "가게진열", "가게진열", "goods_hanging", "가게선반", "신단", "가게벽", "eggs_crates", "공장짐", "medicine_drawers", "바람", "crates_bottles_jar", "scale_platform", "rice_bins"]),
}
KIND |= {
    "사탕상": ["bench_candy", "bench_candy_long", "table_candy_cool"], "만두상": ["bench_dumpling", "bench_wrap", "sheeter_pastry"], "어묵상": ["table_fishball", "bench_wrap"],
    "국수기계": ["noodle_machine", "cutter_noodle", "roller_dough"], "사출기": ["press_plastic", "press_vertical", "press_wheel"], "쇠기계": ["press_wheel", "lathe_metal", "drill_press", "shear_metal"],
    "실기계": ["spinning_frame", "loom_power", "knitter_flat", "winder_cone"], "나무일": ["saw_table", "bench_carpenter"], "종이기계": ["paper_winder", "slitter_paper"],
    "소시지걸이": ["sausage_rack", "cabinet_smoke"], "화덕": ["oven_deck", "oven_brick", "steam_cabinet"],
    "치과의자": ["dentist_chair", "dentist_chair_drill", "dentist_chair_vinyl"], "치과기구": ["dentist_unit", "dentist_unit_round"], "이 작업대": ["denture_case", "bench_denture"], "치과벽": ["chart_teeth", "shelf_denture", "lightbox_xray"],
    "진료벽": ["chart_eyes", "lightbox_xray", "calendar_day"], "약장": ["herb_jars", "drawers_herb"], "약방판매대": ["counter_herb", "counter_wood"],
    "식탁": ["eatery_table", "eatery_round", "condiment_table", "cafe_booth"], "식당부엌": ["noodle_counter", "wok_range", "pots_soup"], "음료": ["drinks_cooler", "fridge_glass", "crates_bottles_jar"],
    "마작상": ["mahjong_table", "mahjong_square"], "이발의자": ["barber_chair", "barber_chair_old", "barber_chair_pump"], "이발거울": ["barber_station", "barber_mirror"],
    "책상": ["school_desk", "school_desk_steel", "table_kinder"], "사무책상": ["office_desk", "desk_steel"],
    "가게선반": ["shop_shelves", "shelf_grocer", "market_rack", "cloth_bolts"], "판매대": ["counter_glass", "counter_tobacco", "counter_wood"], "가게진열": ["jars_sweets", "rack_magazines", "freezer_chest", "cake_case", "shelf_grocer"],
}

# 넓은 방 가운데에 줄지어 놓는 물건. 단면도의 작업장처럼 기계와 짐을 가운데까지 놓되 자리는 지어낸 것이다
MIDDLE = {
    "집": ["밥상", "침대 여럿", "divider_rack", "침대 여럿", "짐", "침대 하나", "의자", "부업"], "학교": ["school_desk_steel", "school_desk_steel", "school_desk"], "식당": ["식탁"],
    "진료소": ["exam_couch", "screen_folding", "기다리는 의자"], "치과": ["치과의자", "dentist_unit_round", "기다리는 의자"], "마작": ["마작상", "마작상", "trolley_tea"], "이발소": ["이발의자", "이발의자", "trolley_barber"],
    "가게": ["가게선반", "eggs_crates", "가게진열", "rice_bins", "공장짐"], "부동산": ["사무책상", "chair_folding", "table_tea"], "한약방": ["약방판매대", "table_pulse", "sack_stack", "carton_stack"],
    "사탕": ["사탕상", "wrapper_candy", "tray_rack", "kettle_candy", "공장짐"], "만두": ["만두상", "roller_dough", "tray_rack", "자루"], "어묵": ["어묵상", "vat_fishball", "공장통", "mincer_meat"],
    "국수": ["noodle_rack", "국수기계", "trays_noodle", "bench_noodle", "자루"], "플라스틱": ["사출기", "사출기", "공장짐", "rack_dolls"], "고무": ["press_rubber", "plungers_pile", "공장짐", "press_vertical"],
    "돼지구이": ["block_chop", "pig_rail", "공장통", "vat_scald"], "소시지": ["sausage_rack", "sausage_rack", "mincer_meat", "crates_basins"], "빵": ["proofer", "sheeter_pastry", "tray_rack", "dough_mixer", "자루"],
    "판금": ["쇠기계", "bench_metal", "welding_set", "공장통"], "방적": ["실기계", "실기계", "bolts_factory"], "봉제": ["sewing_row", "sewing_row", "cutting_table", "bolts_factory", "press_steam"], "목공": ["나무일", "공장짐", "saw_table"],
    "화장지": ["종이기계", "paper_stack", "공장짐"], "장난감": ["bench_toys", "bench_toys", "rack_dolls", "공장짐", "사출기"],
}

FACTORY = ["사탕", "만두", "어묵", "국수", "플라스틱", "고무", "돼지구이", "소시지", "빵", "판금", "방적", "봉제", "목공", "화장지", "장난감"]
# 이 넓이(㎡)는 되어야 들어간다
NEEDS = {"사탕": 9, "만두": 9, "어묵": 9, "국수": 9, "플라스틱": 9, "고무": 9, "치과": 8, "마작": 9, "가게": 8, "이발소": 6, "식당": 9, "진료소": 9, "학교": 10, "부동산": 6, "한약방": 7, "돼지구이": 11, "소시지": 8, "빵": 11, "판금": 9, "방적": 9, "봉제": 10, "목공": 9, "화장지": 10, "장난감": 8}
TOILETS = ["toilet_squat", "toilet_squat", "toilet_step", "toilet_seat", "toilet_tank"]
ONCE = {"blackboard", "신단", "altar_floor", "altar_paper", "그림", "menu_strips", "sign_rates", "map_world", "teacher_desk", "organ_reed", "board_flats", "safe_iron"}  # 넓은 방에도 한 번만

# 창, 문, 하수관, 벽의 등. 창은 방 안에서 보는 것이라 바깥으로 크게 튀어나온 것(철창, 에어컨, 발코니)은 뺐다
KIND |= {
    "창": ["window_steel", "win_slide", "win_slide_four", "win_timber", "win_sunburst", "win_wavebars", "win_squares", "win_lattice", "win_louvre", "win_ochre", "win_floral", "win_screen", "win_arched",
          "win_newspaper", "win_plastic", "win_planks", "win_board", "win_glassblock",
          "win_shelf", "win_pivot", "win_round", "win_hung", "win_hoppers", "win_inward", "win_coloured", "win_slits", "win_taped", "win_hatch", "win_blinds", "win_drying", "win_shutters", "win_blind", "win_ragcurtain", "win_ledge"],
    "일터 창": ["window_steel", "win_factory", "win_exhaust", "win_tophung", "win_slide_four", "win_glassblock", "win_breeze", "win_newspaper", "win_plastic", "win_planks", "win_louvre", "win_board",
            "win_pivot", "win_hoppers", "win_slits", "win_taped", "win_hatch", "win_blinds", "win_bricked", "win_slot", "win_hung", "win_halfwall", "win_wired"],
    # 등. 빛의 색과 세기는 game/props/kit.gd의 LAMPS에 있다
    "집 등": ["lamp_bulb", "lamp_shade", "lamp_ring", "lamp_milk", "lamp_lantern", "lamp_drum", "lamp_arms", "lamp_square", "lamp_dome", "lamp_lotus", "lamp_straw", "lamp_tin", "lamp_paper", "lamp_tap", "lamp_beads"],
    "벽등": ["lamp_tube", "lamp_tube_short", "lamp_tube_shade", "lamp_twin", "lamp_tulip", "lamp_moon", "lamp_halo", "lamp_porcelain", "lamp_pelmet"],
    "일터 등": ["lamp_factory", "lamp_trough", "lamp_batten", "lamp_wellglass", "lamp_pulley", "lamp_string", "lamp_bulb", "lamp_tin"],
    "가게 등": ["lamp_market", "lamp_market", "lamp_string", "lamp_batten", "lamp_shade", "lamp_trough", "lamp_tap"],
    "사무실 등": ["lamp_louvre", "lamp_square", "lamp_batten", "lamp_ring", "lamp_dome", "lamp_milk"],
    "일터 벽등": ["lamp_tube", "lamp_tube_guard", "lamp_tube_shade", "lamp_tube_short", "lamp_twin", "lamp_scissor", "lamp_clamp"],
    "사무실 벽등": ["lamp_tube", "lamp_tube_shade", "lamp_pelmet", "lamp_halo", "lamp_moon"],
    "복도 등": ["lamp_bulb", "lamp_wellglass", "lamp_tin", "lamp_factory", "lamp_shade", "lamp_milk", "lamp_ring", "lamp_dome", "lamp_square",
             "lamp_cage", "lamp_coil", "lamp_block", "lamp_split", "lamp_fluted", "lamp_colander", "lamp_bottle", "lamp_driptin", "lamp_box", "lamp_par", "lamp_tap"],
    "복도 벽등": ["lamp_tube", "lamp_tube_short", "lamp_tube_guard", "lamp_tube_shade", "lamp_bulkhead", "lamp_enamel", "lamp_jar", "lamp_porcelain", "lamp_twin", "lamp_moon", "lamp_bulb_arm",
              "lamp_eye", "lamp_vent", "lamp_board", "lamp_pipefit", "lamp_mini", "lamp_loop", "lamp_ribbed", "lamp_candles", "lamp_lid", "lamp_upright"],
}
DOORS = ["wood", "iron", "paper", "perf", "teal", "bars", "planks", "louvre", "mesh", "diamond", "glass", "patched",
         "poles", "double", "half", "panels", "broken", "expanded", "porthole", "office", "circles", "pipes", "folding", "cloth", "sheet", "bolted", "news", "transom", "rail", "sunray", "slats"]  # home_door_와 home_open_ 뒤에 붙는다
# 창 뒤의 희미한 빛이 비칠 네모(왼쪽, 아래, 오른쪽, 위). 없는 창은 창 크기에서 조금 줄여 쓴다. 이 창들은 턱이나 선반이 틀보다 넓거나 네모나지 않아 빛이 밖으로 샌다
GLOW = {"win_timber": (-0.42, 0.05, 0.42, 1.18), "win_louvre": (-0.36, 0.05, 0.36, 1.05), "win_arched": (-0.38, 0.05, 0.38, 0.74), "win_round": (-0.32, 0.28, 0.32, 0.92),
        "win_ledge": (-0.42, 0.05, 0.42, 1.0), "win_tophung": (-0.44, 0.05, 0.44, 0.9), "win_wired": (-0.44, 0.05, 0.44, 0.95)}
# 계단실의 하수관. 굵은 관은 가운데가 같은 자리라 층마다 다른 것으로 이어진다. 관이 둘인 것은 끊기지 않게 맨 위까지 같은 것을 쓴다
SOIL = ["pipe_soil", "pipe_soil", "pipe_soil_offset", "pipe_soil_pvc", "pipe_soil_clamped", "pipe_soil_boxed", "pipe_soil_flanged", "pipe_soil_loop", "pipe_soil_hatch", "pipe_soil_clay", "pipe_soil_encased", "pipe_soil_flex"]
PAIRED = ["pipe_soil_vent", "pipe_soil_twin"]
OFFICE = {"치과", "진료소", "한약방", "부동산", "학교", "이발소"}  # 사무실 등을 다는 곳
FRESH = {"가게", "식당", "어묵", "돼지구이", "만두", "국수", "마작"}  # 가게 등을 다는 곳
