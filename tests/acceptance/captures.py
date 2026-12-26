"""Local numerical observations of Pajupilli 066976b, pinned to the dec7828 archive."""
from hashlib import sha256
import json
from pathlib import Path


DIRECTORY = Path(__file__).resolve().parents[1]/"fixtures"/"wind"
DIGESTS = {
    "re32": "6850649f9a5013d89d1095ff9f02c64ae74fcee5fe1f6cb3174ed1f27930a506",
    "re39": "fe8fc517bddb87b0af2866aaa7c7e2638075702d6cc12263714abe9191f15d9c",
    "re04": "51ea3fe6883dbe9f76b08a260bf005202c9c9068489f3f7787cd84197a7646ed",
    "re05": "731c945b6f0a865bb641ef2cd1e455c0eef872606c6018bf3616652d7701bf42",
    "re07": "756a514311d58a51ab69514b822479419fd98c8eb040cb6d4f1273f9cdf76e65",
    "re09": "86210e50f6cdc2431876ce93f5967e58170a4f74a4f108a49b94ce793b07cd4f",
    "re12": "f9c1f78293f81ec15eb3f4eada57183b2c8c2589ebc1e42e5c8b8f79618d126c",
    "re13": "1bc5684922373917f56b0e37fe664cb5bafa61007ccdf2fcad570c87df61f034",
    "re14-re15": "d3b8a8063a398fde0d3a7ff08c66f5032235da9f4eb0416312706b7b3a55ca50",
    "re18-re19": "d30e1bfadd0c0fe2b4f875553531cc83975daae3b7466962ca205a08a0e441c9",
    "re25-re26": "379974abb8864cc9be73b6ab0627169e24ed3831fe807d495aaaf6f8d7bb4864",
    "re29-re30": "7a001f756681e6301dfddd0ac904248df80bbf9ee4ee9636839e76572098da4f",
    "xa20": "e1289628a0d6701cd357834a3f74ac5b2741dda399378df15ea99bfe0d156a93",
    "xa21": "4380f8b2102cb2d03cb4abca195e97d495a6ad14d59d299a7b52894daa440301",
    "xa22": "f7a4ce6091c9213db652608c39a6a85634d6689480eb1b663e7dd5dc0ea6a48c",
    "xa23": "581050816db5bfc39c6fcd79ee06761fc7e1eb2c140dbf2da9b5c43fccc3be69",
    "xa24": "ba51f88bef8acfc9560643cfb06d96ffd55f82c7736b1a213d9a903e2529c877",
    "xa25": "80653fa3154233bfb27b120f13c7504e834928f23a2811460336cc0d238cd4c8",
}


def capture(name):
    expected = DIGESTS[name]
    raw = (DIRECTORY/(name+"-pajupilli.json")).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Changed wind capture {name}")
    return json.loads(raw)
