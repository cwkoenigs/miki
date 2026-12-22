# Practices

What every project of the team has to settle one way or another. `miki drift` asks each question of every
decision record, and compares the answers. The team keeps this list: add a question that two projects could
answer differently and should not, and take out one that each project is right to answer its own way. A question
asks one thing.

## Questions

- Which branches lead to production
- How a change reaches production
- Who or what has to review a change before it lands
- What has to pass before a change lands or is released
- How a failing or flaky test is treated
- How a release is numbered
- Which tool installs the dependencies and locks them
- Whether a dependency is pinned to one version
- Which operating systems are supported
- Where secrets are kept
- How a secret is handed to the program or agent that needs it
- Where the settings of one machine or one person are kept
- Which database or store holds the data
- How a change to the database schema is applied
- What data tests and development may use
- How a save is kept from overwriting someone else's change
- How a command reports its result to a program
- What a coding agent may do without asking
- Where open work is written down
