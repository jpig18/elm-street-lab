// Steady transport of a passive gas on a finished simpleFoam flow, one field per source in system/exhaustDict.
//     div(phi c) - laplacian((nu + nut/Sct) c) = S
// Every source is a box that emits 1 unit per second. OpenFOAM does the discretisation and the solving.
// Then writes cell centres, volumes, wind, eddy viscosity and every c as float32, one file per processor, for the Python side.
#include "fvCFD.H"
#include "StringStream.H"
#include <fstream>
int main(int argc, char *argv[])
{
    #include "setRootCase.H"
    #include "createTime.H"
    instantList times = runTime.times(); runTime.setTime(times.last(), times.size() - 1);
    #include "createMesh.H"
    IOdictionary dict(IOobject("exhaustDict", runTime.system(), mesh, IOobject::MUST_READ, IOobject::NO_WRITE));
    auto here = [&](const word& n) { return IOobject(n, runTime.timeName(), mesh, IOobject::MUST_READ, IOobject::NO_WRITE); };
    volVectorField U(here("U"), mesh); volScalarField nut(here("nut"), mesh); surfaceScalarField phi(here("phi"), mesh);
    // simpleFoam stops with a small mass imbalance in every cell. Remove it, or the gas would not add up.
    {
        volScalarField p(here("p"), mesh); mesh.setFluxRequired(p.name()); p.primitiveFieldRef() = 0; p.correctBoundaryConditions(); const scalar before = gSum(scalarField(mag(fvc::div(phi)().primitiveField())*mesh.V()));
        for (label i = 0; i < 4; ++i) { fvScalarMatrix fix(fvm::laplacian(dimensionedScalar(dimTime, 1), p, "laplacian(D,c)") == fvc::div(phi)); fix.solve(mesh.solver("fix")); phi -= fix.flux(); }
        Info<< "volume imbalance " << before << " to " << gSum(scalarField(mag(fvc::div(phi)().primitiveField())*mesh.V())) << " m3/s" << endl;
    }
    const scalar Sct(dict.get<scalar>("Sct")); const label loops(dict.get<label>("loops")); const scalar tol(dict.get<scalar>("tolerance"));
    const dictionary& sources = dict.subDict("sources"); PtrList<volScalarField> all(sources.size()); label n = 0;
    for (const entry& e : sources)
    {
        const vector a(e.dict().get<vector>("min")), b(e.dict().get<vector>("max")); const volScalarField D("D", nut/e.dict().getOrDefault<scalar>("Sct", Sct) + dimensionedScalar(dimViscosity, 1.5e-5));
        volScalarField S(IOobject("S", runTime.timeName(), mesh), mesh, dimensionedScalar(dimless/dimTime, 0));
        // The share of each cell inside the box, so the source keeps its shape on any mesh
        forAll(mesh.C(), c)
        {
            const scalar h = Foam::cbrt(mesh.V()[c]); scalar f = 1;
            for (direction d = 0; d < 3; ++d) { const scalar x = mesh.C()[c][d]; f *= max(scalar(0), min(b[d], x + h/2) - max(a[d], x - h/2))/h; }
            S[c] = f;
        }
        const scalar total = gSum(scalarField(S.primitiveField()*mesh.V())); S.primitiveFieldRef() /= total;
        const word name("c_" + e.keyword()); IOobject io(name, runTime.timeName(), mesh, IOobject::NO_READ, IOobject::NO_WRITE);
        std::string text("dimensions [0 0 0 0 0 0 0]; internalField uniform 0; boundaryField {");
        forAll(mesh.boundary(), i)
        {
            const word t(mesh.boundary()[i].type());
            text += mesh.boundary()[i].name() + " { " + (polyPatch::constraintType(t) ? "type " + t + ";" : t == "wall" ? "type zeroGradient;" : "type inletOutlet; phi phi; inletValue uniform 0; value uniform 0;") + (t == "processor" ? " value uniform 0;" : "") + " } ";
        }
        IStringStream is(text + "}"); const dictionary fields(is);
        all.set(n, new volScalarField(io, mesh, fields)); volScalarField& c = all[n]; ++n;
        // Solve for the correction with a simple stable scheme until the sharper scheme is in balance
        scalar change = 1, out = 0, left = 1; label i = 0; volScalarField d(IOobject("d", runTime.timeName(), mesh), mesh, fields);
        for (; i < loops && (change > tol); ++i)
        {
            const volScalarField r("r", S - fvc::div(phi, c, "div(phi,c)") + fvc::laplacian(D, c, "laplacian(D,c)")); left = gSum(scalarField(mag(r.primitiveField())*mesh.V()));
            d.primitiveFieldRef() = 0; d.correctBoundaryConditions();
            fvScalarMatrix eqn(fvm::div(phi, d, "div(phi,d)") - fvm::laplacian(D, d, "laplacian(D,c)") == r); eqn.solve(mesh.solver("c"));
            c.primitiveFieldRef() += (i < 2 ? 1. : i < 20 ? .8 : .5)*d.primitiveField(); c.correctBoundaryConditions();
            change = gSum(scalarField(mag(d.primitiveField())*mesh.V()))/max(gSum(scalarField(mag(c.primitiveField())*mesh.V())), VSMALL);
            out = 0; forAll(mesh.boundary(), p) if (mesh.boundary()[p].type() == "patch") out += gSum(scalarField(phi.boundaryField()[p]*c.boundaryField()[p] - D.boundaryField()[p]*c.boundaryField()[p].snGrad()*mesh.boundary()[p].magSf()));
        }
        Info<< name << " loops " << i << " change " << change << " unbalanced " << left << " leaves " << out << " of 1, lowest " << gMin(c.primitiveField()) << " highest " << gMax(c.primitiveField()) << endl;
    }
    const vector lo(dict.get<vector>("keepMin")), hi(dict.get<vector>("keepMax")); std::vector<float> row;
    forAll(mesh.C(), c)
    {
        const point& p = mesh.C()[c]; if (!(cmptMin(p - lo) > 0 && cmptMin(hi - p) > 0)) continue;
        for (const scalar v : {p.x(), p.y(), p.z(), mesh.V()[c], U[c].x(), U[c].y(), U[c].z(), nut[c]}) row.push_back(float(v));
        forAll(all, i) row.push_back(float(all[i][c]));
    }
    std::ofstream f((runTime.globalPath()/("cells" + Foam::name(Pstream::myProcNo()) + ".bin")).c_str(), std::ios::binary); f.write(reinterpret_cast<const char*>(row.data()), row.size()*sizeof(float));
    Info<< "End" << endl; return 0;
}
