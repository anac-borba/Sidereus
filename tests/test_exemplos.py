from sidereus.exemplos import listar

TOI = {"rowupdate": "2025-03-01", "toi_created": "2021-01-01"}


def test_cada_rotulo_leva_a_data_em_que_ficou_conhecido():
    candidatos = [
        {**TOI, "tid": "10", "toi": "1.01", "tfopwg_disp": "CP", "pl_orbper": "3.0"},
        {**TOI, "tid": "11", "toi": "2.01", "tfopwg_disp": "FP", "pl_orbper": "4.0"},
        {**TOI, "tid": "12", "toi": "3.01", "tfopwg_disp": "PC", "pl_orbper": "4.0"},
        {**TOI, "tid": "13", "toi": "4.01", "tfopwg_disp": "KP", "pl_orbper": "40.0"},
        {**TOI, "tid": "14", "toi": "5.01", "tfopwg_disp": "CP", "pl_orbper": "5.0"},
    ]
    planetas = [{"tic_id": "TIC 10", "pl_orbper": "3.001", "disc_pubdate": "2026-02"}]
    saida = listar(candidatos, planetas, {1: {10: "a", 11: "b", 14: "e"}, 2: {10: "c"}, 3: {10: "d"}})
    assert [x["tic"] for x in saida] == [10, 11, 14]
    assert saida[0]["setores"] == [1, 2]
    assert [x["candidatos"][0]["data"] for x in saida] == ["2026-02", "2025-03-01", ""]
