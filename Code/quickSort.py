unSortedData = [2,5,1,8,9,23,2,5,6]

def quickSort(data, start, end):
    pivot = start
    low = start+1
    high = end
    

    while low <= high:
        while data[low] <= data[pivot]:
            low += 1

        while data[high] >= data[pivot]:
            high -= 1

        temp = data[low]
        data[low] = data[high]
        data[high] = temp

    temp = data[pivot]
    data[pivot] = data[high]
    data[high] = temp

    quickSort(data, high+1, end)
    quickSort(data, start, high-1)

    return data 


    


print(quickSort(unSortedData, 0, len(unSortedData)-1))
