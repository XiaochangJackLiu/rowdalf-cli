//! Resolve fixed clinical members inside protected, flat collection roots.
use super::*;
use std::{fs, path::PathBuf};

type Stamp = (String, u64, u64, i64, i64);

#[derive(Serialize, Deserialize, PartialEq, Eq)]
pub(super) struct Identity {
    file: Stamp,
    catalog: Option<Stamp>,
}

pub(super) struct Located {
    pub identity: Identity,
    path: PathBuf,
    catalog: Option<PathBuf>,
}

#[cfg(unix)]
fn identity(ctx: &Context<'_>, path: &Path) -> Result<Stamp> {
    use std::os::unix::fs::MetadataExt;
    owned(path, ctx.uid, false)?;
    let meta = fs::symlink_metadata(path)?;
    if meta.nlink() != 1 {
        return Err(Error::Denied);
    }
    Ok((
        path.to_str().ok_or(Error::Denied)?.to_owned(),
        meta.dev(),
        meta.ino(),
        meta.ctime(),
        meta.ctime_nsec(),
    ))
}
#[cfg(not(unix))]
fn identity(_: &Context<'_>, _: &Path) -> Result<Stamp> {
    Err(Error::Denied)
}

pub(super) fn resolve(ctx: &Context<'_>, id: &str, g: &Grant) -> Result<Located> {
    locate(ctx, id, g).map_err(|_| Error::Denied)
}

fn locate(ctx: &Context<'_>, id: &str, g: &Grant) -> Result<Located> {
    if !component(id) || !component(&g.collection) {
        return Err(Error::Denied);
    }
    let (path, ext) = unique_path(ctx, id, &g.collection)?;
    let expected = match g.format {
        Format::XptV5 | Format::XptV8 => "xpt",
        Format::Rds => "rds",
        Format::DatasetJson => "json",
        Format::Sas7bdat => "sas7bdat",
        _ => return Err(Error::Denied),
    };
    if ext != expected {
        return Err(Error::Denied);
    }
    let catalog = g
        .catalog
        .then(|| path.with_file_name(format!("{id}.sas7bcat")));
    let files = Identity {
        file: identity(ctx, &path)?,
        catalog: catalog.as_deref().map(|p| identity(ctx, p)).transpose()?,
    };
    Ok(Located {
        identity: files,
        path,
        catalog,
    })
}

pub(super) fn detect(ctx: &Context<'_>, id: &str, collection: &str) -> Result<Format> {
    let (path, ext) = unique_path(ctx, id, collection)?;
    identity(ctx, &path)?;
    match ext.as_str() {
        "rds" => Ok(Format::Rds),
        "json" => Ok(Format::DatasetJson),
        "sas7bdat" => Ok(Format::Sas7bdat),
        "xpt" => {
            use sas_xport::sas::xport::{XportFileVersion, XportReader};
            let reader =
                XportReader::from_file(fs::File::open(path)?).map_err(|_| Error::Denied)?;
            match reader.metadata().file_version() {
                XportFileVersion::V5 => Ok(Format::XptV5),
                XportFileVersion::V8 => Ok(Format::XptV8),
            }
        }
        _ => Err(Error::Denied),
    }
}

fn unique_path(ctx: &Context<'_>, id: &str, collection: &str) -> Result<(PathBuf, String)> {
    if !component(id) || !component(collection) {
        return Err(Error::Denied);
    }
    let root = ctx.workspace.join("collections");
    owned(&root, ctx.uid, true)?;
    let dir = root.join(collection);
    owned(&dir, ctx.uid, true)?;
    let mut found = None;
    for item in fs::read_dir(&dir)? {
        let path = item?.path();
        if !path
            .file_stem()
            .and_then(|s| s.to_str())
            .is_some_and(|s| s.eq_ignore_ascii_case(id))
        {
            continue;
        }
        let ext = path
            .extension()
            .and_then(|s| s.to_str())
            .unwrap_or_default()
            .to_ascii_lowercase();
        if !matches!(ext.as_str(), "xpt" | "rds" | "json" | "sas7bdat") {
            continue;
        }
        if found.replace((path, ext)).is_some() {
            return Err(Error::Denied);
        }
    }
    found.ok_or(Error::Denied)
}

pub(super) fn inspect(
    ctx: &Context<'_>,
    id: &str,
    g: &Grant,
) -> Result<(super::super::source::Source, Registration)> {
    enrollment_stage!("resolve");
    let located = resolve(ctx, id, g)?;
    if g.fields.is_empty() || g.fields.keys().any(|k| !component(k)) {
        return Err(Error::Denied);
    }
    let binding = Binding::managed(located.path, g.format, located.catalog, g.domains.clone());
    let (source, schema) = binding.inspect_member(id).map_err(|_| Error::Denied)?;
    enrollment_stage!("identity");
    if resolve(ctx, id, g)?.identity != located.identity {
        return Err(Error::Denied);
    }
    enrollment_stage!("registration");
    for (name, kind) in &g.fields {
        if !schema
            .fields
            .iter()
            .any(|f| f.name == *name && f.data_type == kind)
            || (g.domains.contains_key(name) && !matches!(kind.as_str(), "string" | "factor"))
        {
            return Err(Error::Denied);
        }
    }
    let registration = Registration {
        files: located.identity,
        content: source.content.clone(),
        schema: hash(encode(&schema.fields)?.as_bytes()),
    };
    Ok((source, registration))
}

pub(super) fn schema(
    ctx: &Context<'_>,
    id: &str,
    g: &Grant,
) -> Result<super::super::schema::Schema> {
    let located = resolve(ctx, id, g)?;
    let binding = Binding::managed(located.path, g.format, None, Map::new());
    let (_, schema) = binding.inspect_member(id).map_err(|_| Error::Denied)?;
    enrollment_stage!("identity");
    if resolve(ctx, id, g)?.identity != located.identity {
        return Err(Error::Denied);
    }
    Ok(schema)
}
