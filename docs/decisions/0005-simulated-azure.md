# 5. Test Terraform against a simulated Azure

**Decision.** CI uses `terraform test` with a mocked provider. It never signs in to Azure.

**Why.** It's free, quick, safe on a public repo, and there are no credentials to steal. The real provider still checks every setting, so wrong names and invalid values fail. The tests then check the things that matter most, such as "nothing is public".

**What it costs.** It can't catch problems that only Azure knows about, such as quota, name clashes or a feature missing in a region.

**With a real subscription.** Add a plan on each pull request using GitHub's OIDC sign-in, so there's still no stored secret, and a nightly deploy-and-destroy of dev.
