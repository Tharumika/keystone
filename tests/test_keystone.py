import relate

from keystone.queries import exclusive_names, rank


def test_a_busy_flower_can_strand_fewer_insects_than_a_quieter_one():
    conn = relate.connect(":memory:")
    visits = [
        ("Busy", "Shared"),
        ("Busy", "AlsoShared"),
        ("Quiet", "OnlyHere"),
        ("Quiet", "Shared"),
        ("Other", "AlsoShared"),
    ]
    for plant, pollinator in visits:
        conn.execute(
            """
            MERGE (p:Plant {network: $n, name: $plant})
            MERGE (a:Pollinator {network: $n, name: $pollinator})
            MERGE (a)-[:VISITS]->(p)
            """,
            {"n": "demo", "plant": plant, "pollinator": pollinator},
        )
    rows = {row["plant"]: row for row in rank(conn, "demo")}
    assert rows["Busy"]["visitors"] == 2
    assert rows["Busy"]["stranded"] == 0
    assert rows["Quiet"]["visitors"] == 2
    assert exclusive_names(conn, "demo", "Quiet") == ["OnlyHere"]
    conn.close()
