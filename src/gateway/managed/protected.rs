//! Resolve v2 against the current organization and its active registration.
//! Compile the central grants at enrollment. Every submission requires
//! the identical registered snapshot and current managed revocation fence.
use super::*;
use crate::gateway::v2::policy::Policy as Query;

pub(in crate::gateway) struct Snapshot {
    pub policy: Query,
    pub record: store::Revision,
    pub authority: String,
}

impl Guard {
    pub(in crate::gateway) fn worker_limits(&self) -> Result<(u64, usize)> {
        let authority = self.assignment.organization.as_ref().ok_or(Error::Denied)?;
        Ok(authority.query()?.worker_limits())
    }
    pub(in crate::gateway) fn protected(
        &mut self,
        ctx: &Context<'_>,
        tx: &Transaction<'_>,
        dataset: &str,
        enrolling: bool,
    ) -> Result<Snapshot> {
        if !ctx.cfg.organization || ctx.grant.ok_or(Error::Denied)?.review {
            return Err(Error::Denied);
        }
        self.verify_policy(ctx, tx)?;
        let org = self.assignment.organization.as_ref().ok_or(Error::Denied)?;
        let policy = org.query()?;
        let binding = &policy.binding;
        if binding.workspace != self.assignment.workspace
            || binding.dataset != dataset
            || binding.epoch != self.assignment.epoch
        {
            return Err(Error::Denied);
        }
        let active = Active::load(tx)?;
        if active.epoch != binding.epoch || active.revision == 0 {
            return Err(Error::Denied);
        }
        let g = active.grants.get(dataset).ok_or(Error::Denied)?;
        let asset = active.assets.get(dataset).ok_or(Error::Denied)?;
        let record = store::current(tx, dataset)?.ok_or(Error::Denied)?;
        if g.collection != binding.collection
            || record.source.input_bytes()? > policy.source_budget()
            || record.policy_version != binding.epoch
            || asset.content != record.source.content
            || encode(&record.policy)? != encode(&g.policy(&record.source)?)?
        {
            return Err(Error::Denied);
        }
        if enrolling {
            let (source, registration) = files::inspect(ctx, dataset, g)?;
            if &registration != asset
                || encode(&record.source)? != encode(&source)?
                || encode(g)? != encode(&org.compile(ctx, dataset)?)?
            {
                return Err(Error::Denied);
            }
        }
        let authority = hash(
            encode(&(
                "protected-v2",
                ctx.uid,
                &self.digest,
                &org.digest,
                &active,
                &record,
            ))?
            .as_bytes(),
        );
        self.assignment.datasets = active.grants;
        self.checked.insert(dataset.to_owned());
        self.finish(ctx, tx)?;
        Ok(Snapshot {
            policy: policy.clone(),
            record,
            authority,
        })
    }
}
