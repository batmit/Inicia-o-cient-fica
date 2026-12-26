#ifndef BaB_H
#define BaB_H

typedef struct {
    double **custo;
    int n;
    int *rota;
    int *melhorRota;
    unsigned char *visitado;
    double melhorCusto;
    int erroMemoria;
} BB;

typedef struct {
    const Instancia *inst;

    int *rotaInicial;
    int *qtdDronesCliente;

    double *tempoLivreDrone;

    double melhorMakespan;

} BBTotal;


double branchAndBoundCaminhao(double **custo, int n, int *melhorRota);




#endif