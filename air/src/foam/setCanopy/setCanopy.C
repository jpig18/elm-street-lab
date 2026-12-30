// Writes the leaf area density LAD [1/m] and drag coefficient Cd for the trees in system/canopyDict.
// Each crown is an ellipsoid or a box. A cell that is partly inside gets the matching share, from 64 points in the cell.
#include "fvCFD.H"
int main(int argc, char *argv[])
{
    #include "setRootCase.H"
    #include "createTime.H"
    #include "createMesh.H"
    IOdictionary dict(IOobject("canopyDict", runTime.system(), mesh, IOobject::MUST_READ, IOobject::NO_WRITE));
    volScalarField LAD(IOobject("LAD", runTime.timeName(), mesh, IOobject::NO_READ, IOobject::AUTO_WRITE), mesh, dimensionedScalar(dimless/dimLength, 0), "zeroGradient");
    volScalarField Cd(IOobject("Cd", runTime.timeName(), mesh, IOobject::NO_READ, IOobject::AUTO_WRITE), mesh, dimensionedScalar(dimless, dict.get<scalar>("Cd")), "zeroGradient");
    const List<vector> centre(dict.get<List<vector>>("centres")), half(dict.get<List<vector>>("halves"));
    const scalar lad(dict.get<scalar>("LAD")); const bool box(dict.getOrDefault<bool>("box", false));
    scalar volume = 0;
    forAll(mesh.C(), c)
    {
        const point& p = mesh.C()[c]; const scalar s = Foam::cbrt(mesh.V()[c]); label in = 0;
        for (label q = 0; q < 64; ++q)
        {
            const point a(p + s*vector((q%4 + 0.5)/4 - 0.5, ((q/4)%4 + 0.5)/4 - 0.5, (q/16 + 0.5)/4 - 0.5));
            forAll(centre, i)
            {
                const vector d(cmptDivide(a - centre[i], half[i]));
                if (box ? cmptMax(cmptMag(d)) < 1 : magSqr(d) < 1) { ++in; break; }
            }
        }
        LAD[c] = lad*in/64.0; volume += mesh.V()[c]*in/64.0;
    }
    reduce(volume, sumOp<scalar>()); Info<< "crown volume " << volume << " m3" << endl;
    LAD.correctBoundaryConditions(); LAD.write(); Cd.write(); return 0;
}
