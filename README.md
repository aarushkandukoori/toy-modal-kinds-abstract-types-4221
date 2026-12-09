# How much mode crossing an abstract type signature keeps

On synthetic types and a toy two-axis mode lattice, the demo measures how many safe cross-thread uses a checker rejects when abstract types carry no kind, one constant kind, or a kind that is a monotone function of the type argument.

Inspired by Peters et al., Mode Crossing (Proceedings of the ACM on Programming Languages). This is a small toy illustration on synthetic data. It is not a reproduction of the paper,
it does not use the paper's data, and it says nothing about the paper's own results.

Project page: https://aarushkandukoori.github.io/toy-modal-kinds-abstract-types-4221/

## Run it

    pip install numpy matplotlib
    python3 src/run_demo.py

It generates its own synthetic data with fixed seeds, runs in under a minute, prints a summary and writes
`results/results.json` and `results/figure.png`. Two runs give identical numbers.

## What it showed (synthetic data, one toy setup)

| result | value |
|---|---|
| Constructors whose kind has the b join (m meet x) form | 12 |
| Abstract constructors checked (count) | 12 |
| Sites where argument view differs from expanded (count) | 0 |
| Unsafe uses accepted, all views (count) | 0 |
| Acceptance rate, expanded view (share 0.3, depth 4) | 0.4507 |
| Acceptance rate, argument view (share 0.3, depth 4) | 0.4507 |
| Acceptance rate, constant view (share 0.3, depth 4) | 0.383 |
| Acceptance rate, opaque view (share 0.3, depth 4) | 0.2607 |
| Safe uses rejected, constant view (share 0.3, depth 4) | 0.1501 |
| Safe uses rejected, opaque view (share 0.3, depth 4) | 0.4216 |
| Safe uses rejected, constant view (share 0.3, depth 6) | 0.1653 |
| Safe uses rejected, opaque view (share 0.3, depth 6) | 0.4262 |

- In this toy run, all 12 of 12 random abstract type constructors had kind tables of the form b join (m meet x), and 6 of 12 had a kind that depends on their argument.
- At abstract share 0.3 and depth 4 (3000 synthetic use sites), the argument-dependent view accepted 0.451 of uses, the same as the expanded toy reference, and there were 0 sites where the two views differed.
- Giving each constructor one constant kind accepted 0.383 of uses and rejected 0.150 of truly safe uses. Treating abstract types as opaque accepted 0.261 and rejected 0.422 of safe uses.
- At depth 6 with abstract share 0.3, the share of safe uses rejected was 0.165 for the constant view and 0.426 for the opaque view.
- Across all views there were 0 unsafe acceptances, so in this toy setting the coarser views only lost permissiveness, never safety.

## Limits

- This is a toy illustration on synthetic types and use sites the code generates, with a small lattice of the toy's own design. It does not use the paper's data or system.
- It uses one fixed-seed library of 12 constructors, so the rates describe this one random setup and may shift with other seeds or settings.
- It is not a test or reproduction of the paper's method. It only illustrates the general idea that argument-dependent kinds can keep crossings that coarser kinds give up.

## Proposal

A one-page proposal for a small follow-up project is in `docs/proposal.pdf`.

## License

MIT. Made by Aarush Kandukoori, Carnegie Mellon University. Contact: akanduko@andrew.cmu.edu
