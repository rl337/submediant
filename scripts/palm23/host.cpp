// Include the original access, cell and instrument computations from the pinned tree.
#include <cstdio>
#include <cmath>
#include "Tao.h"
#include "TaoCell.h"
#include "TaoAccessPoint.h"
Tao tao;
struct Row { int xmax; TaoCell *cells; };
class TaoInstrument {
public:
    TaoCell nodes[6][7]{};
    Row rows[6]{};
    TaoCell* node(int x,int y) {
        return x>=0 && y>=0 && x<7 && y<6 ? &nodes[y][x] : nullptr;
    }
    TaoInstrument(bool connected) {
        for(int y=0;y<6;y++) {
            rows[y]={6,nodes[y]};
            for(int x=0;x<7;x++) {
                auto& c=nodes[y][x];
                c.mass=8; c.inverseMass=.125f; c.velocityMultiplier=.997f;
                if(!connected) continue;
                c.north=node(x,y+1); c.south=node(x,y-1);
                c.east=node(x+1,y); c.west=node(x-1,y);
                c.neast=node(x+1,y+1); c.nwest=node(x-1,y+1);
                c.seast=node(x+1,y-1); c.swest=node(x-1,y-1);
                if(x>0 && x<6 && y>0 && y<5) c.mode=TAO_CELL_HAS_8_NEIGHBOURS;
            }
        }
    }
    TaoAccessPoint point(float x, float y, int count=4) {
        TaoAccessPoint p;
        int i=int(x),j=int(y);
        p.X_=x-i; p.Y_=y-j; p.X=1-p.X_; p.Y=1-p.Y_;
        p.cella=node(i,j);
        if(count>=2) p.cellb=node(i+1,j);
        if(count>=3) p.cellc=node(i,j+1);
        if(count>=4) p.celld=node(i+1,j+1);
        return p;
    }
    float total() {
        float s=0;
        for(auto& row:nodes) for(auto& c:row) s+=c.force;
        return s;
    }
    void probe(int n, int k) {
        node(2+k%2,2+k/2)->velocity=1;
        auto p=point(2.25f,2.75f,n);
        p.applyForce(1);
        printf("%.9g %.9g\n",p.getVelocity(),total());
    }
    void strike(float x,float y) {
        for(int k=0;k<128;k++) {
            calculateForces(0,5);
            if(!k) point(x,y).applyForce(1);
            calculatePositions(0,5);
            for(auto& row:nodes) for(auto& c:row) printf("%.9g ",c.position);
            printf("\n");
        }
    }
    void calculateForces(int,int);
    void calculatePositions(int,int);
};
#include "dynamics.inc"
int main(int argc,char** argv) {
    for(int n=1;n<=4;n++) for(int k=0;k<4;k++) TaoInstrument(false).probe(n,k);
    TaoInstrument(true).probe(4,0);
    TaoInstrument(true).strike(2,2);
    TaoInstrument(true).strike(2.25f,2.75f);
    TaoInstrument(true).strike(3.6f,1.3f);
}
