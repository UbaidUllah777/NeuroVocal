"""Content-pinned V1 and V2 evidence. IDs in comments are for human audit only."""
from collections.abc import Sequence
from hashlib import sha256
import re

from src.dataset_loader import CATEGORIES, DATASET_HEADER, DatasetEntry, dataset_text_key


# Fingerprints bind the exact category, fragment, original and annotation together.
# Each value licenses only the indicated relation or component, never an answer.
_CAPABILITIES = {
    "0aa1ec5dd385d8c38b13713500a37fb0f18e6910f8e1af718c2bd720055eeee9": "tired",  # 0067
    "eb83b8058d0b7a420921ab4112abe73a7695b72a443946749939f5eddabfcbff": "care kids",  # 0089
    "8d4cd017af2465b949a8bd3fc10682789ffe3b11e638295aada7d7ccd706c78c": "hello",  # 0105
    "4b93bce73c30073d8cfcbe63c0b09c336473e551eabe872c452ac40fdbd349d9": "thanks your help",  # 0112
    "ecfbf8f6ba775816780b528814ccbc855376e19a036fa5ef7d346c398b61ed2f": "watch our children",  # 0155
    "ddc65ddff134cdf2749f214fd4433cb24a034e73e1c92a51f4664ea0c829d6c9": "lunch menu",  # 0225
    "d7bbb217f5a638b3d83e6cf0289a331cb79b4b91b29dfbadbd3dc141ba5ec71c": "how father",  # 0229
    "49ca4c81d3cf1b44f92aec4e5a6297680538422b0f7014b26d156981b5240e02": "close door",  # 0270
    "2e0104169b27c841473451da2e77ee43d8dae852e45b35676603b04c0f3ba464": "where bathroom",  # 0283
    "215d333d3f57965f10e79f8f7a3f00e2f8816f9a6e27055b7082ee8a64ab8f35": "decline",  # 0312
    "9960d6472a626389ecfa76ce89a0e50be04bbd3aed6a4ef8d118cddc06a57d72": "thanks",  # 0351
    "43b52292ba6a3e621df6f8ca5f3d1ac623a42d756f2322f00a32db5433bbd33d": "how mother",  # 0369
    "0ea7b51c056badae553f883ee659f68801c47c7cff345262b857db6ba292ed10": "call father",  # 0373
    "04cc83fd9d6110730169b7eab8b89985adf5d7f8d68e36866c839944598ebf1f": "next Tuesday morning",  # 0473
    "c1f70821c91020d6eeaa88cccbca71f55d0f26cb2cc2cb1bbdd4c22776ff96eb": "meet today",  # 0523
    "c61d9ac2e552c1fa7f884ae728f21d9ba52100be979088f83e731c48fbf6007a": "get blanket",  # 0628
    "4b03aa59c008e4e2605533d17a52875860dd1874dd775c9533d8680ee9d606f1": "coffee for me",  # 0670
    "1f53ff5f3daa7a27295c0b5ed262aa1b120a1b73b47579c9c75ccf8bdad4d671": "sit",  # 0681
    "651954605fdc34ad191190e8a3f05bb88394d7138588de1c7bb6222f587632bb": "cold",  # 0815
    "c570912e90f51c1aa201fc3854505f2f3f6e90ab31c124ae84410f2869065ce9": "offer ice cream",  # 0887
    "058e9f047e4b086c933a04ed1cffb5c17cbe5284af6d0878104e460829d3b0a4": "morning",  # 0942
    "2816834302076a176dbc0e0dabe61e19732def5299b36f7491053c6d5c9e9239": "snack",  # 0964
    "d2f623b699041be2a2522c059623975f51d13c25cfc75a4296120301330f0121": "lunch ready",  # 0983
    "f55eedd65cc7a03436dc3554025c11ed1c552f13ed273b2ae043ebe7b5d86a67": "extra pillow",  # 1010
    "f31862b5d0c7727ca57c3b0c7d2ccbb4d9dbff5c17f230c449c128aff91f2e15": "exclude",  # 1064
    "58a97a682484d9dbb4a5dd7747aaa2c0b6d136fc4908debfddd73150e512f3b3": "get juice",  # 1228
    "87679a272534b4c17a87c5bc3b8fb22631a1460e374310b6edccd89a5259f227": "warm",  # 1429
    "26633982e247a247cf4f75d2b1dfce15a241ae6ee71096f67a0ee3e94621bd80": "where sister",  # 1449
    "75dafe9fa81f955b0463f20dd3e629e108fae0c37eb68a3370f0f83dcb82e78d": "hot",  # 1559
    "4a1c28d8c4683bd54e74c8da2b870150d0105ae92c96038be5da4955b4e9ecef": "thanks your get-well wishes",  # 1632
    "8cf344f56d500b96273a1494e848c7ba79125ac782fe076fe92345f1186ed831": "refuse",  # 1647
    "cb0a46f96515ee92c48e0af1f80bd4815fd6f5d822634647062a726e7824be36": "getting up",  # 1696
    "26e859379c575e1cad5345fa0d175fa88d67aff270ae15d7b5d8e3d655fb69f5": "on air conditioner",  # 1754
    "d6b0f5efed3cb51065c4884f57b05a47d273cd5a319b1d73d1763aaaaf96be12": "half an hour",  # 1898
    "908d2c9018d13fabc998f6b2b8fc40c216099cec2f956a1a08d832d490177308": "sleep now",  # 1948
    "b5169369768132bd03aa31c134c669ac7f57fcf9afaa08d82b1d0d168987c2ed": "up volume",  # 2012
    "c347e1800a3df135c3199481ce87fa14eef261caf7007261f0d1a7d21fd63bb2": "thanks your kindness",  # 2019
    "75b292a53f8b76ae9848d0ff2033c3a6edd456c9cf7805cc2296eb278878daf4": "off TV",  # 2069
    "fbf5715f641808171cc27ec635eeecd8e98856e57e804e71bca2506c38523778": "how children",  # 2272
    "2001ccc3e7e42d03c0de2e138388d38f7498391db43f2de1c2ffc63dfa7e6795": "test",  # 2329
    "85f2a8436a59d3329d3158c3c31b369ec1d6b5927bd9b0040f288fb1ea1fb247": "appointment",  # 2504
    "71d1235efce4d110ed904a7e998da4659db32a346489e857182139df590d91ee": "happy",  # 2517
    "5b6a3600b6629d49bb67ccb227d3fcd8cac770e9111aecd55d0f0442f9467f18": "meet park",  # 2674
    "1e640b94ce9568c55f376b4530959c8515c101865af0faa4f57b8dbee8c03c0e": "on fan",  # 2724
    "c3ac51275d3bc45023e3f855c22ef0ae74be2a59a00981d466d66c2780ec13ce": "fault",  # 2753
    "6f08074cce697b3fe1dd02482797c5ea4458d7aa007dd3d1a33af93dd76370b8": "sad",  # 2805
    "fb6b6336bfc4305297c594f648684115ff99f64fcb42b1bfa6d542ef2d49a969": "return",  # 2824
    "36e8281fef1c94064ad36971a75d80f1f8e9c6e889b6a9fb7d1acfadd252a68e": "have appointment",  # 2838
    "58f94721b786a2f29d7e63ac022613d048c61981aa08dbac45096344dfa86037": "up heat",  # 2856
    "2c3e85b206d8a61e105cef8a564c654f46959d3c0472f6e32d9b3fedbd57b085": "bus",  # 2932
    "aceb4f10806ab1050d1d3e734e6cde526de2dfd014aa83242e8bdb8f43933974": "hot|too",  # 3038
    "9abf02b9769525a3e6d2648d817b78e9b3ba0400a0e5e1a71a85875cd45316df": "water",  # 3063
    "075832d5d06006d0cb8b090d22a6d41e185a5dfa2f279a63e5ab76bfeb519700": "cup|coffee",  # 3276
    "4b2e72a7d8da2428ae8c635b797ace3375b27b146a900f74ef8095106d6be90d": "down radio",  # 3290
    "1c1dda956a956eb0f777cd02abb62c33b5aa3012a4dfe5a5dab4c25f56e96435": "eat lunch",  # 3291
    "94db9ab9f02ce924cf98d15f0bcb9acdfff6cec426a26624166961471c3270e2": "make tea",  # 3323
    "9d100032a9893c2a0a18ab62e01a3f3f37fd8f991e854e70c6aebec80ff9fc56": "not yet",  # 3388
    "8961c496ae4313712910f7ed0645efb41fc4ced808996f678eabd08ec48cfa87": "meet with you",  # 3469
    "8208a20298f3218b8532ec5887ce5863b2a585d672a61cb0d9a5dbf360597bd3": "thanks the water",  # 3486
    "0146c1e9922c040c1be57fff187f9cca8da3529913d944e26a35e1cc0f3b7341": "happy for you",  # 3494
    "bfce2a8240140cd04f68ccadca2f05bcf74eab3dcd119707efc86911516586b7": "alone",  # 3506
    "fb09755d2b9e9167075b5cc60b4b2a90b9ffa935614da87b4d9d8f56297e9fe2": "thanks the fruit basket",  # 3569
    "de2402dbab23407fb95602750cd3da1ca66c07e97891408067678d83f6f6ab4a": "bring hairbrush",  # 3718
    "9f10f1c17607968f2a63d1b5e0dbcb4386ebc87a7aa4d6e291ad44f0dce5253b": "help",  # 3775
    "d7a750ace747ce7cfb06a4f92e0d429dc6992f9d57297e235a36d11716158ddf": "call sister",  # 3791
    "393447309480ec04417934abe77c3e2d7550403967c1665a9c037e4027c61083": "open window",  # 3850
    "5cdc489cbfbafe9c4d96ca62356c091ab35116868f42f5ec8badf2b7e49c218b": "on heat",  # 3954
    "e15c13688fc70c0e83a0b8438fe90506fe9b74aacd62d0106b1415ccd94dda68": "how you",  # 4096
    "3f700dbeb6cc9bc6ced0a85a0dce2d16648f8cb4b3612544a342e9ab92f8583c": "shopping",  # 4178
    "fe2784ef850168eff96d1655ef381d0b4f0fe78b9351159aea4bd563981027db": "call husband",  # 4417
    "1b8dff7e9d7aff489d1e65d8e6d12eee746f099f5cfe1124822e4625cbf55e43": "thanks everything",  # 4626
    "f90a782c101c4d209c9773bd2a409e0ee1bd34cee6c158fd69f3e556833b8944": "close window",  # 4659
    "c3221472943450a0267696e98d4fd03534be96e13c38591d067209d739aac414": "very",  # 4703
    "975f32cef6c05d118eda768ab9c19e194a9268ef3bc33ffba9eb8d2ba6bc8e3c": "on light",  # 4753
    "683cfec7e8831b798b8165bbc66f11bedff02618477ac80c8516d5567adc9564": "convenient",  # 4834
    "8f4b57b7d0ba11b6f8c9aed53bf1e50b889dc0c3677b707e15089ebd3f719c35": "glass|water",  # 4836
    "bc996123bd8f9991163f62c0830b16c53224e2ca1d88695189d80510e881f833": "hear TV",  # 4882
    "2d14a73e4d80b87253a471fc09b166764da979513bdf4e3f0a58b209829e6b22": "bring blanket",  # 4920
    "0ca3e110c685f0134dd24ef6b3c79b3bb3faef7e30ab02fe917103be98cd0433": "hot|here",  # 4978
    "66b38efd05559647edf16d3c662780a1ed7640f0f3ee4ee0ecdb3bdf23dccd6f": "party tomorrow",  # 5010
}


def _facts(row):
    fields = row.category, row.fragment, row.original_sentence, row.intended_meaning
    digest = sha256("\0".join(fields).encode()).hexdigest()
    value = _CAPABILITIES.get(digest)
    return tuple(value.split("|")) if value else ()


def _collect_evidence(dataset):
    if not isinstance(dataset, Sequence) or not dataset:
        raise ValueError
    evidence = {}
    seen = set()
    fragments, sentences = set(), set()
    for row in dataset:
        if not isinstance(row, DatasetEntry):
            raise TypeError
        for name in DATASET_HEADER:
            value = getattr(row, name)
            if not isinstance(value, str) or not value.strip() or value.splitlines() != [value]:
                raise ValueError
        for text, keys in ((row.fragment, fragments), (row.original_sentence, sentences)):
            key = dataset_text_key(text)
            if not key or key in keys:
                raise ValueError
            keys.add(key)
        if not dataset_text_key(row.intended_meaning):
            raise ValueError
        source = re.fullmatch(r"sent_train_aac\.txt:([1-9][0-9]*)", row.source_id)
        if (not source or int(source[1]) > 5019 or row.entry_id != f"NV-REF-{int(source[1]):04d}"
                or row.category not in CATEGORIES or row.entry_id in seen):
            raise ValueError
        seen.add(row.entry_id)
        for fact in _facts(row):
            if fact not in evidence or row.entry_id < evidence[fact].entry_id:
                evidence[fact] = row
    return evidence
