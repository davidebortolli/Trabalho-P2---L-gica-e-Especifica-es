#include <iostream>

// === Função merge1 corrigida ===
void merge1(const int V1[], const int V2[], int V3[], int tam1, int tam2)
{
    int pos1 = 0, pos2 = 0, pos3 = 0;

    while (pos1 < tam1 && pos2 < tam2) {
        if (V1[pos1] <= V2[pos2]) {
            V3[pos3++] = V1[pos1++];
        } else {
            V3[pos3++] = V2[pos2++];
        }
    }

    while (pos1 < tam1) {
        V3[pos3++] = V1[pos1++];
    }

    while (pos2 < tam2) {
        V3[pos3++] = V2[pos2++];
    }
}

int main() {
    int A[] = {1, 3, 5};
    int B[] = {2, 4, 6, 8};
    int C[7];

    merge1(A, B, C, 3, 4);

    std::cout << "Merge resultante: ";
    for (int i = 0; i < 7; i++) std::cout << C[i] << " ";
    std::cout << std::endl;

    return 0;
}
