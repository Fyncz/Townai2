"""THE LAST CHECKMATE — 120s. Lila (voice-16), Harold (voice-12). Finish: Qg8+ Rxg8 Nf7#. """
DUR = 120.0
FPS = 30

T_HAROLD = 7.35
T_SIT = 19.29
T_CLOCK = 32.28
T_TRY1 = 45.65
T_ROOKCAP1 = 47.88
T_RESET1 = 49.2
T_TRY2 = 52.54
T_ROOKCAP2 = 54.24
T_RESET2 = 55.86
T_MEMORY = 55.86
T_LAMPS = 63.02
T_HINT = 70.9
T_GRANDPA = 83.72
T_QUEEN = 86.64
T_ROOKCAP = 88.56
T_KNIGHT = 90.02
T_MATE = 92.68
T_MATED = 93.03
T_FREE = 100.4
T_HOME = 104.1
T_PHONE = 105.7
T_ENDMSG = 105.7
T_ENDCARD = 113.48
TITLE_END = 3.4
END_S = 112.48

VO = [
    ('li_a', 0.0, 5.55, 0.0, 'lila', ["I haven't played chess in nine years, not since my grandfather died at these park tables."]),
    ('li_a', 6.17, 7.13, 5.97, 'lila', ['I stopped coming here.']),
    ('li_a', 7.83, 15.21, 7.35, 'lila', ['But every day, old Harold Vale sits at table six, same coat, same board, same trapped black king.']),
    ('li_a', 16.41, 20.13, 15.15, 'lila', ['Photographs show him there in 1987, the day Grandpa died.']),
    ('li_b', 0.0, 3.45, 19.29, 'lila', ['That Tuesday, I finally sat down opposite him.']),
    ('li_b', 4.33, 6.77, 23.16, 'lila', ["We were wondering when you'd come, he said."]),
    ('li_b', 7.71, 13.55, 26.02, 'lila', ["White to move, mate in two, finish your grandfather's game, or stay for the rematch."]),
    ('li_b', 14.71, 21.59, 32.28, 'lila', ["I looked at the pieces, grandpa's silver knight, and the clock beside us was ticking backwards."]),
    ('hv_a', 0.0, 2.23, 39.58, 'harold', ["Don't reach for the easy capture, Miss Venn."]),
    ('hv_a', 2.57, 5.57, 42.23, 'harold', ['Your grandfather reached for greed, and look where we are.']),
    ('li_c', 0.0, 1.81, 45.65, 'lila', ['I tried the knight first.']),
    ('li_c', 2.33, 3.23, 47.88, 'lila', ['His rook took it.']),
    ('li_c', 3.79, 6.71, 49.2, 'lila', ['The board flashed, and every piece was back.']),
    ('li_c', 7.51, 8.79, 52.54, 'lila', ['I tried my queen next.']),
    ('li_c', 9.49, 10.69, 54.24, 'lila', ['His rook took her too.']),
    ('li_c', 11.43, 15.41, 55.86, 'lila', ['And every reset, something small went missing from me.']),
    ('li_c', 16.07, 17.21, 60.26, 'lila', ["My mother's phone number."]),
    ('li_c', 17.99, 18.77, 61.82, 'lila', ["Grandpa's laugh."]),
    ('li_c', 19.81, 23.51, 63.02, 'lila', ['At noon, the park emptied, lamps burning in daylight.']),
    ('li_c', 24.41, 27.75, 67.14, 'lila', ['He had watched a hundred players fail the same way.']),
    ('hv_b', 0.0, 2.09, 70.9, 'harold', ['Not the knight, not yet, child.']),
    ('hv_b', 2.73, 4.95, 73.41, 'harold', ['Guard the square, then give everything away.']),
    ('hv_b', 5.37, 7.31, 76.05, 'harold', ['The king is smothered by his own men.']),
    ('hv_b', 7.69, 10.39, 78.41, 'harold', ['He only needs one gift to close the trap.']),
    ('li_d', 0.0, 1.77, 81.53, 'lila', ['Then, I heard Grandpa.']),
    ('li_d', 2.71, 3.63, 83.72, 'lila', ["Mate isn't greed."]),
    ('li_d', 4.59, 5.75, 85.06, 'lila', ['Mate is letting go.']),
    ('li_d', 6.65, 8.15, 86.64, 'lila', ['Queen takes g8.']),
    ('li_d', 8.89, 9.93, 88.56, 'lila', ['His rook gave chase.']),
    ('li_d', 10.65, 11.91, 90.02, 'lila', ['Then my knight jumped home.']),
    ('li_d', 12.63, 13.19, 91.7, 'lila', ['F7.']),
    ('li_d', 14.01, 14.59, 92.68, 'lila', ['Checkmate.']),
    ('li_d', 15.61, 17.51, 93.68, 'lila', ['The clock stopped at last.']),
    ('li_d', 18.57, 20.07, 96.0, 'lila', ['Thank you, Harold whispered.']),
    ('li_d', 20.81, 22.87, 97.92, 'lila', ['I can finally lose properly.']),
    ('li_d', 23.79, 27.07, 100.4, 'lila', ['He stood and walked out of the park a free man.']),
    ('li_d', 27.99, 29.17, 104.1, 'lila', ['I went home free, too.']),
    ('li_d', 30.35, 33.03, 105.7, 'lila', ['Until midnight, when my phone lit up.']),
    ('li_d', 33.85, 35.71, 108.8, 'lila', ['H. Vale, 1987.']),
    ('li_d', 37.17, 37.57, 111.08, 'lila', ['Your move.']),
]
