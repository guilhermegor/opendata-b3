# FPR readable names (#175)

Branch `feat/175-fpr-readable-names`.

## Done

- [x] `INFERIDO_FPR_DESCR` / `INFERIDO_FPR_DESCR_FONTE` appended by `PrimitiveRiskFactorsReader.read()`,
      raw `FPR_NM` and every row preserved.
- [x] Rules seeded only from B3's e-mail of 10/08/2026 (10 families), each row carrying its source.
- [x] Unit tests and pt-BR docs.

## Open (not in this PR)

- [x] Counted the real `CF*` family in the FP20261211 file: CFB/CFC/CFH/CFM match `CF[A-Z]`; CFHF11,
      CFHF15 and CFII11 do not. Whether B3 calls CFH/CFM commodity curves still needs its confirmation.
- [ ] Join `MP`/`MO` (`Descrição do Qualificador`) as a risk-role column with a tie-break rule.
- [ ] `FR` + `MT` cross-join, possibly its own issue.
- [ ] Coverage gate against a real file; needs a fixture of a real `FP`.
- [ ] Ask B3 about `FTIE`, `CNL` and the unlabelled macro factors.
